import copy
import json
from dataclasses import replace
import pytest
from fastapi.testclient import TestClient
from auditpilot.app import create_app
from auditpilot.config import Settings, initial_results, parse_targets_csv
from auditpilot.engine import allowed_request, clean_url, cookie_metadata, findings_for, classify
from auditpilot.reports import csv_report, csv_safe, html_report
from auditpilot.service import AuditService
from auditpilot.store import Store, BusyError


@pytest.fixture
def settings(tmp_path):
    return Settings(data_dir=tmp_path)


def test_csv_import_validates_all_rows_and_preserves_unique_order(settings):
    urls=[item['url'] for item in settings.catalog()]
    result=parse_targets_csv('\ufeffurl\n'+urls[1]+'\n'+urls[0]+'\n'+urls[1],settings)
    assert result=={'target_ids':['early','gated'],'duplicates_omitted':1}


@pytest.mark.parametrize('text',['wrong\nvalue','url,url\na,b','url\nhttps://example.test','url\nhttp://127.0.0.1:8788/api/health','url\nhttp://127.0.0.1:8788/fixtures/gated?private=do-not-reflect','url\nhttp://demo:example@127.0.0.1:8788/fixtures/gated','url\n'])
def test_csv_rejects_wrong_scope_without_echoing_submitted_values(settings,text):
    with pytest.raises(ValueError) as error:parse_targets_csv(text,settings)
    assert 'do-not-reflect' not in str(error.value)
    assert 'example.test' not in str(error.value)


def test_queue_limit_and_cancel_transition_are_persistent(settings):
    store=Store(settings.data_dir/'test.sqlite3')
    runs=[store.create(['gated'],initial_results(['gated'],settings)) for _ in range(3)]
    with pytest.raises(BusyError):store.create(['gated'],initial_results(['gated'],settings))
    assert store.start(runs[0]['id'])
    assert not store.start(runs[0]['id'])
    assert store.request_cancel(runs[0]['id'])['status']=='running'
    assert store.get(runs[0]['id'])['cancel_requested']
    assert store.request_cancel(runs[1]['id'])['status']=='cancelled'
    assert not store.start(runs[1]['id'])
    reopened=Store(settings.data_dir/'test.sqlite3');reopened.recover()
    assert reopened.get(runs[0]['id'])['status']=='interrupted'
    assert reopened.get(runs[1]['id'])['status']=='cancelled'
    assert reopened.get(runs[2]['id'])['status']=='interrupted'


def test_second_process_lease_cannot_recover_an_active_workspace(settings):
    store=Store(settings.data_dir/'test.sqlite3');first=AuditService(settings,store);first.start()
    try:
        run=store.create(['gated'],initial_results(['gated'],settings))
        second=AuditService(settings,store)
        with pytest.raises(RuntimeError,match='already owned'):second.start()
        assert store.get(run['id'])['status']=='queued'
    finally:first.stop()


def test_cookie_and_url_observations_exclude_sensitive_values():
    cookie={'name':'ap_analytics','value':'fixture-only-private-marker','domain':'127.0.0.1','path':'/fixtures','httpOnly':False,'secure':False,'sameSite':'Lax'}
    result=cookie_metadata(cookie)
    assert 'value' not in result and 'fixture-only-private-marker' not in json.dumps(result)
    assert clean_url('https://demo:example@example.test/path?private=example#fragment')=='https://example.test/path'
    assert clean_url('data:text/plain,private-content')=='data:<blocked>'
    assert allowed_request('http://127.0.0.1:8788/fixtures/gated','http://127.0.0.1:8788')
    assert not allowed_request('http://127.0.0.1:8788/api/runs','http://127.0.0.1:8788')
    assert not allowed_request('https://example.test/fixtures/gated','http://127.0.0.1:8788')


def test_missing_acceptance_signal_is_inconclusive_instead_of_a_false_match():
    snapshot={'analytics_cookies':0,'signal_requests':0}
    target={'branches':{'accept':{'before':snapshot,'after':snapshot,'action':{'status':'observed_change'}},'reject':{'before':snapshot,'after':snapshot,'action':{'status':'observed_change'}}}}
    target['findings']=findings_for(target)
    assert classify(target)=='inconclusive'
    assert any(item['code']=='accept_signal_missing' for item in target['findings'])


def test_report_escaping_partial_state_and_csv_formula_protection(settings):
    store=Store(settings.data_dir/'test.sqlite3');run=store.create(['gated'],initial_results(['gated'],settings));store.finish(run['id'],'cancelled');run=store.get(run['id'])
    run['results']['targets'][0]['name']='<script>example</script>'
    report=html_report(run,settings.data_dir).decode()
    assert 'Partial audit' in report and '&lt;script&gt;' in report and '<script>example</script>' not in report
    rows=csv_report(run).decode('utf-8-sig')
    assert 'cancelled' in rows and 'not_observed' in rows
    assert csv_safe(' =1+1')=="' =1+1"


def test_api_scope_validation_exports_and_origin_guards(settings):
    with TestClient(create_app(settings),base_url=settings.origin) as client:
        assert client.get('/api/health').json()['mode']=='controlled-local-demo'
        assert len(client.get('/api/catalog').json()['targets'])==3
        assert client.post('/api/runs',json={'target_ids':['unknown']}).status_code==422
        assert client.post('/api/runs',json={'target_ids':['gated','gated']}).status_code==400
        assert client.post('/api/runs',json={'target_ids':['gated']},headers={'origin':'https://example.test'}).status_code==403
        response=client.post('/api/runs',json={'target_ids':['gated'],'unwanted':'do-not-reflect-this-content'})
        assert response.status_code==422 and 'do-not-reflect-this-content' not in response.text
        assert client.get('/api/runs/not-a-run/files/report.html').status_code==404
        assert client.get('/fixtures/unknown').status_code==404
        assert client.get('/api/demo.csv').text.count('/fixtures/')==3
        assert client.post('/api/import',json={'csv':'x'*70000}).status_code==413
        assert client.get('/api/health',headers={'host':'example.test'}).status_code==400


def test_streamed_request_limit_without_content_length(settings):
    with TestClient(create_app(settings),base_url=settings.origin) as client:
        response=client.post('/api/import',content=iter([b'{"csv":"',b'x'*70000,b'"}']),headers={'content-type':'application/json'})
        assert response.status_code==413
