"""Native integration: no fake browser or HTTP transport."""
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
import pytest


@pytest.mark.integration
def test_real_browser_evidence_and_process_recovery(tmp_path):
    with socket.socket() as socket_:
        socket_.bind(('127.0.0.1',0));port=socket_.getsockname()[1]
    base=f'http://127.0.0.1:{port}'
    root=Path(__file__).resolve().parents[1]
    log=(tmp_path/'server.log').open('w')
    process=None

    def request(path,body=None):
        data=None if body is None else json.dumps(body).encode()
        with urllib.request.urlopen(urllib.request.Request(base+path,data=data,headers={'Content-Type':'application/json'}),timeout=5) as response:
            return json.load(response)

    def wait(predicate,timeout=30):
        start=time.monotonic()
        while time.monotonic()-start<timeout:
            try:
                value=predicate()
                if value:return value
            except (urllib.error.URLError,ConnectionError):pass
            time.sleep(.1)
        raise AssertionError('Native runtime condition timed out')

    def start():
        nonlocal process
        process=subprocess.Popen([sys.executable,'-m','auditpilot','--port',str(port),'--data-dir',str(tmp_path/'data')],cwd=root,stdout=log,stderr=log)
        wait(lambda:request('/api/health'),timeout=10)

    def stop():
        nonlocal process
        if process and process.poll() is None:
            process.send_signal(signal.SIGINT)
            try:process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.kill();process.wait();raise AssertionError('Server did not stop cooperatively')

    try:
        start()
        run=request('/api/runs',{'target_ids':['gated','early','broken']})
        done=wait(lambda:(lambda value:value if value['status']=='completed' and value['reports_ready'] else None)(request('/api/runs/'+run['id'])))
        targets={target['id']:target for target in done['results']['targets']}
        assert [targets[key]['status'] for key in ['gated','early','broken']]==['expected','review','inconclusive']
        gated=targets['gated']['branches']
        assert gated['accept']['before']['analytics_cookies']==0
        assert gated['accept']['after']['analytics_cookies']==1
        assert gated['reject']['before']['analytics_cookies']==0
        assert gated['reject']['after']['analytics_cookies']==0
        assert gated['reject']['after']['signal_requests']==0
        assert targets['early']['branches']['reject']['after']['analytics_cookies']==1
        assert targets['early']['branches']['reject']['after']['signal_requests']==0
        assert all(branch['action']['status']=='no_observable_change' for branch in targets['broken']['branches'].values())
        assert done['results']['environment']['chromium']
        text=json.dumps(done)
        assert all(marker not in text for marker in ['synthetic-session-value','synthetic-analytics-value','synthetic-storage-value','?fixture='])
        for target in targets.values():
            for branch in target['branches'].values():
                for phase in ['before','after']:
                    snapshot=branch[phase]
                    assert all('value' not in cookie for cookie in snapshot['cookies'])
                    with urllib.request.urlopen(base+'/api/runs/'+run['id']+'/files/'+snapshot['screenshot']) as response:
                        assert response.read(8)==b'\x89PNG\r\n\x1a\n'
        for file in ['report.html','report.csv','results.json']:
            with urllib.request.urlopen(base+'/api/runs/'+run['id']+'/files/'+file) as response:
                data=response.read();assert len(data)>100
                if file=='report.html':assert b'data:image/png;base64,' in data
        active=request('/api/runs',{'target_ids':['gated','early','broken']})
        wait(lambda:request('/api/runs/'+active['id'])['results']['targets'][0]['branches'].get('accept',{}).get('before'))
        queued=request('/api/runs',{'target_ids':['gated']})
        assert queued['status']=='queued'
        stop();start()
        assert request('/api/runs/'+run['id'])['status']=='completed'
        interrupted=request('/api/runs/'+active['id']);pending=request('/api/runs/'+queued['id'])
        assert interrupted['status']=='interrupted' and pending['status']=='interrupted'
        assert any(target['status']=='partial' for target in interrupted['results']['targets'])
        assert pending['results']['targets'][0]['branches']=={}
        assert pending['reports_ready']
        time.sleep(.5)
        assert request('/api/runs/'+queued['id'])['status']=='interrupted'
        receipt={'completedRun':True,'freshContextIsolation':True,'targets':{key:value['status'] for key,value in targets.items()},'all12ScreenshotsArePNG':True,'cookieValuesAndQueriesExcluded':True,'all3ExportsDownloaded':True,'completedHistorySurvivesRestart':True,'activeRunInterruptedWithPartialEvidence':True,'queuedRunInterruptedWithoutReplay':True,'environment':done['results']['environment']}
        (tmp_path/'runtime-verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
        output=os.environ.get('AUDITPILOT_VERIFICATION_RECEIPT')
        if output:Path(output).write_text(json.dumps(receipt,indent=2)+'\n')
    finally:
        stop();log.close()
