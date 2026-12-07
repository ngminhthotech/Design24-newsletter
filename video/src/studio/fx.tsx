import React from "react";
import { AbsoluteFill, Easing, interpolate, random, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Audio } from "@remotion/media";
import { useLook } from "./looks";

// Hiệu ứng "bùng nổ" cho video Studio (người dùng muốn video hiện đại, bùng nổ, cuốn hút; 04/12/2026):
// nổ hạt nhiều màu, sóng xung kích, tia sáng, chớp trắng, vệt sáng quét chéo và rung khung ở các khoảnh khắc chính.

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const out = Easing.bezier(0.16, 1, 0.3, 1);
const LEN = 28;

const Star: React.FC<{ s: number; c: string }> = ({ s, c }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" style={{ display: "block" }}>
    <path d="M12 0 L14.5 9.5 L24 12 L14.5 14.5 L12 24 L9.5 14.5 L0 12 L9.5 9.5 Z" fill={c} />
  </svg>
);

// Một vụ nổ tại (x, y): chớp sáng, vòng sóng, tia, hạt bay ra rơi nhẹ. size: bán kính tầm bay (px).
export const Burst: React.FC<{ at: number; x?: number; y?: number; size?: number; seed?: string | number; n?: number; colors?: string[]; rays?: boolean; sound?: "boom" | "sparkle" | "none"; vol?: number }> = ({
  at,
  x = 540,
  y = 860,
  size = 420,
  seed = 0,
  n = 22,
  colors,
  rays = true,
  sound = "sparkle",
  vol = 0.35,
}) => {
  const frame = useCurrentFrame();
  const look = useLook();
  const t = frame - at;
  const cols = colors ?? [look.accent, look.block, "#FFFFFF", look.tones.ink.accent ?? look.accent, look.tones.dark.accent ?? look.block];
  const sfx =
    sound !== "none" ? (
      <Sequence from={Math.max(0, Math.round(at) - 1)} durationInFrames={20} layout="none">
        <Audio src={staticFile(sound === "boom" ? "boom.wav" : "sparkle.wav")} volume={vol} />
      </Sequence>
    ) : null;
  if (t < 0 || t > LEN) return sfx;
  const p = interpolate(t, [0, LEN], [0, 1], { ...clamp, easing: out });
  const fade = interpolate(t, [LEN * 0.55, LEN], [1, 0], clamp);
  const ring = interpolate(t, [0, 16], [0, 1], { ...clamp, easing: out });
  return (
    <>
      {sfx}
      <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, pointerEvents: "none", zIndex: 50 }}>
        {/* chớp sáng */}
        <div style={{ position: "absolute", left: -size * 0.45, top: -size * 0.45, width: size * 0.9, height: size * 0.9, borderRadius: "50%", background: "radial-gradient(circle, rgba(255,255,255,.95) 0%, rgba(255,255,255,.4) 35%, rgba(255,255,255,0) 70%)", opacity: interpolate(t, [0, 2, 9], [0, 1, 0], clamp), scale: String(0.4 + 0.8 * ring) }} />
        {/* vòng sóng xung kích */}
        <div style={{ position: "absolute", left: -size, top: -size, width: size * 2, height: size * 2, borderRadius: "50%", border: `${14 * (1 - ring) + 2}px solid ${cols[0]}`, opacity: 1 - ring, scale: String(0.1 + 0.9 * ring) }} />
        <div style={{ position: "absolute", left: -size * 0.7, top: -size * 0.7, width: size * 1.4, height: size * 1.4, borderRadius: "50%", border: `${8 * (1 - ring) + 1}px solid #fff`, opacity: (1 - ring) * 0.8, scale: String(0.05 + 0.95 * interpolate(t, [2, 18], [0, 1], { ...clamp, easing: out })) }} />
        {/* tia */}
        {rays &&
          Array.from({ length: 12 }).map((_, i) => {
            const a = (i / 12) * 360 + random(`${seed}-r`) * 30;
            const len = size * (0.55 + 0.4 * random(`${seed}-l${i}`));
            const grow = interpolate(t, [0, 7, 16], [0, 1, 1], { ...clamp, easing: out });
            const cut = interpolate(t, [6, 18], [0, 1], { ...clamp, easing: out });
            return (
              <div key={`r${i}`} style={{ position: "absolute", left: 0, top: -7, width: len, height: 14, transformOrigin: "0 50%", rotate: `${a}deg`, overflow: "hidden" }}>
                <div style={{ position: "absolute", left: len * cut, width: len * (grow - cut), height: "100%", borderRadius: 99, background: `linear-gradient(90deg, rgba(255,255,255,0), ${cols[i % 2]})` }} />
              </div>
            );
          })}
        {/* hạt */}
        {Array.from({ length: n }).map((_, i) => {
          const r = (k: string) => random(`${seed}-${i}-${k}`);
          const a = r("a") * Math.PI * 2;
          const d = size * (0.45 + 0.65 * r("d")) * p;
          const px = Math.cos(a) * d;
          const py = Math.sin(a) * d + 160 * p * p * r("g");
          const s = 20 + 30 * r("s");
          const c = cols[Math.floor(r("c") * cols.length)];
          const shape = Math.floor(r("k") * 4);
          const style: React.CSSProperties = { position: "absolute", left: px - s / 2, top: py - s / 2, opacity: fade, scale: String(1 - 0.4 * p), rotate: `${r("rot") * 720 * p}deg` };
          if (shape === 0) return <div key={i} style={{ ...style, width: s, height: s, borderRadius: "50%", background: c }} />;
          if (shape === 1) return <div key={i} style={{ ...style, width: s * 0.6, height: s * 1.3, borderRadius: 4, background: c }} />;
          if (shape === 2) return <div key={i} style={style}><Star s={s * 1.4} c={c} /></div>;
          return <div key={i} style={{ ...style, width: s, height: s, border: `5px solid ${c}`, borderRadius: "50%" }} />;
        })}
      </div>
    </>
  );
};

// Vệt sáng quét chéo cả màn hình (đặt ở mỗi lần cắt cảnh)
export const Glint: React.FC<{ at: number }> = ({ at }) => {
  const frame = useCurrentFrame();
  const t = frame - at;
  if (t < 0 || t > 12) return null;
  const x = interpolate(t, [0, 12], [-900, 1500], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  return (
    <AbsoluteFill style={{ pointerEvents: "none", overflow: "hidden", mixBlendMode: "screen" }}>
      <div style={{ position: "absolute", left: x, top: -400, width: 260, height: 2800, rotate: "24deg", background: "linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.55), rgba(255,255,255,0))" }} />
      <div style={{ position: "absolute", left: x + 220, top: -400, width: 70, height: 2800, rotate: "24deg", background: "linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.4), rgba(255,255,255,0))" }} />
    </AbsoluteFill>
  );
};

// Đường tốc độ toả từ tâm (lúc chuyển cảnh)
export const SpeedLines: React.FC<{ at: number; color?: string }> = ({ at, color = "#fff" }) => {
  const frame = useCurrentFrame();
  const t = frame - at;
  if (t < 0 || t > 14) return null;
  const o = interpolate(t, [0, 3, 14], [0, 0.7, 0], clamp);
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: o }}>
      <svg width={1080} height={1920}>
        {Array.from({ length: 36 }).map((_, i) => {
          const a = (i / 36) * Math.PI * 2 + random(`sl${at}`) ;
          const r0 = 380 + 260 * random(`sl${at}-${i}`) + t * 40;
          const r1 = r0 + 500;
          return <line key={i} x1={540 + Math.cos(a) * r0} y1={900 + Math.sin(a) * r0} x2={540 + Math.cos(a) * r1} y2={900 + Math.sin(a) * r1} stroke={color} strokeWidth={4 + 6 * random(`sw${i}`)} strokeLinecap="round" />;
        })}
      </svg>
    </AbsoluteFill>
  );
};

// Rung khung + nhún zoom sau mỗi cú va (frames: các khung có va chạm)
export const shakeAt = (frame: number, impacts: number[], amp = 16) => {
  let dx = 0;
  let dy = 0;
  let z = 1;
  for (const f of impacts) {
    const t = frame - f;
    if (t < 0 || t > 14) continue;
    const k = Math.exp(-t / 4);
    dx += Math.sin(t * 2.7 + f) * amp * k;
    dy += Math.cos(t * 3.3 + f) * amp * 0.7 * k;
    z += 0.035 * k;
  }
  return { transform: `translate(${dx}px, ${dy}px) scale(${z})` };
};
