import {
  ArrowRight,
  Check,
  X,
  DownloadSimple,
  ArrowSquareOut,
  Flask,
  ClockCounterClockwise,
  Info,
  Play,
  ShieldCheck,
  UploadSimple,
  Warning,
  GridFour,
} from "@phosphor-icons/react";
const icons = {
  arrow: ArrowRight,
  check: Check,
  close: X,
  download: DownloadSimple,
  external: ArrowSquareOut,
  flask: Flask,
  history: ClockCounterClockwise,
  info: Info,
  play: Play,
  shield: ShieldCheck,
  upload: UploadSimple,
  warning: Warning,
  grid: GridFour,
};
export function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const Glyph = icons[name as keyof typeof icons] ?? Info;
  return <Glyph size={size} aria-hidden="true" />;
}
