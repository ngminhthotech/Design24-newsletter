import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Pop } from "../artboard/steps";
import { Ico } from "../kienthuc/kit";
import { headStyle, useLook, useTone } from "./looks";
import { Burst } from "./fx";
import { PhotoCard, photoBox, PhotoInfoContext, usePhoto } from "./photo";
import { Background, BOTTOM, clamp, type CollageScene, type PhotoNote, type RealScene, type SceneProps, SeedContext, Title, TOP, W } from "./scenes";

// Cảnh dùng ảnh chụp ngoài đời thật (Flickr, Wikimedia... qua autopost/photos.py) để video chân thực, sinh động:
// ảnh đặt trong khung trắng như ảnh in, chuyển động chậm (Ken Burns), khoanh và dán nhãn trực tiếp lên ảnh.

const GREEN = "#19C37D";
const RED = "#FF3B3B";

// Vòng khoanh vẽ tay + nhãn trên ảnh
const Ring: React.FC<{ n: PhotoNote; t: number; w: number; h: number; color: string; ink: string }> = ({ n, t, w, h, color, ink }) => {
  const look = useLook();
  if (t <= 0 || n.x === undefined || n.y === undefined) return null;
  const cx = n.x * w;
  const cy = n.y * h;
  const r = (n.r ?? 0.14) * w;
  const len = Math.PI * 2 * r * 1.08;
  const right = cx < w * 0.55;
  const below = cy < h * 0.5;
  return (
    <>
      <svg style={{ position: "absolute", left: cx - r - 12, top: cy - r * 0.8 - 12, overflow: "visible" }} width={r * 2 + 24} height={r * 1.6 + 24}>
        <ellipse cx={r + 12} cy={r * 0.8 + 12} rx={r} ry={r * 0.8} fill="none" stroke={color} strokeWidth={9} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - Math.min(1, t * 1.3))} transform={`rotate(-6 ${r + 12} ${r * 0.8 + 12})`} style={{ filter: "drop-shadow(0 3px 6px rgba(0,0,0,.4))" }} />
      </svg>
      <div
        style={{
          position: "absolute",
          [right ? "left" : "right"]: right ? Math.min(cx + r * 0.3, w - 40) : Math.min(w - (cx - r * 0.3), w - 40),
          [below ? "top" : "bottom"]: below ? cy + r * 0.8 + 6 : h - (cy - r * 0.8 - 6),
          background: color,
          color: ink,
          ...headStyle(look),
          textTransform: "none",
          letterSpacing: 0,
          fontSize: 38,
          lineHeight: 1.1,
          padding: "10px 20px 12px",
          borderRadius: look.radius > 16 ? 16 : 6,
          whiteSpace: "nowrap",
          boxShadow: "0 10px 24px rgba(0,0,0,.35)",
          opacity: Math.min(1, t * 2),
          scale: String(0.6 + 0.4 * Math.min(1, t * 1.6)),
          transformOrigin: right ? "0 0" : "100% 0",
          rotate: right ? "-2deg" : "2deg",
        }}
      >
        {n.text}
      </div>
    </>
  );
};

// Nhãn dán (không chỉ vào vị trí cụ thể)
const Sticker: React.FC<{ n: PhotoNote; t: number; i: number }> = ({ n, t, i }) => {
  const look = useLook();
  const ok = n.ok !== false;
  return (
    <div style={{ display: "inline-flex", alignItems: "center", gap: 12, background: "#fff", color: look.inkLight, fontFamily: look.body, fontWeight: 800, fontSize: 48, padding: "12px 28px 12px 14px", borderRadius: 999, boxShadow: "0 12px 26px rgba(0,0,0,.25)", opacity: Math.min(1, t * 2), scale: String(0.5 + 0.5 * Math.min(1, t * 1.4)), rotate: `${i % 2 ? 2 : -2}deg`, border: `4px solid ${ok ? look.accent : RED}` }}>
      <span style={{ width: 48, height: 48, borderRadius: "50%", background: ok ? look.accent : RED, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <Ico name={n.ok === false ? "x" : n.ok ? "check" : "eye"} size={30} color="#fff" stroke={3.2} />
      </span>
      {n.text}
    </div>
  );
};

const Kicker: React.FC<{ text: string; icon?: string; bg: string; ink: string; delay?: number }> = ({ text, icon = "eye", bg, ink, delay = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const look = useLook();
  const p = spring({ frame: frame - delay, fps, config: { damping: 12, stiffness: 200, mass: 0.6 } });
  return (
    <div style={{ display: "inline-flex", alignItems: "center", gap: 12, background: bg, color: ink, ...headStyle(look), fontSize: 32, letterSpacing: 2, textTransform: "uppercase", padding: "8px 22px 8px 14px", borderRadius: 999, scale: String(p), boxShadow: "0 8px 20px rgba(0,0,0,.2)" }}>
      <Ico name={icon} size={32} color={ink} stroke={2.8} />
      {text}
    </div>
  );
};

// ---------- 11. Ví dụ ngoài đời: một ảnh chụp thật, khoanh và dán nhãn ----------
export const Real: React.FC<SceneProps<RealScene>> = ({ s, vd }) => {
  const frame = useCurrentFrame();
  const look = useLook();
  const tone = useTone(s.bg, "paper");
  const { aspect: a0 } = usePhoto(s.photo);
  // Khung ảnh gần vuông cho to, rõ trên màn hình dọc (ảnh ngang bị cắt bớt hai bên)
  const aspect = Math.min(1.15, Math.max(0.8, a0));
  const notes = s.notes ?? [];
  const pinned = notes.filter((n) => n.x !== undefined && n.y !== undefined);
  const loose = notes.filter((n) => n.x === undefined || n.y === undefined);
  const top = TOP + (s.title ? 230 : 110);
  const bottom = BOTTOM - (loose.length ? 40 + loose.length * 100 : 20);
  const box = photoBox(aspect, W - 120, bottom - top - 28);
  const y0 = top + (bottom - top - box.h - 28) / 2;
  const enter = spring({ frame: frame - 2, fps: 30, config: { damping: 14, stiffness: 120, mass: 0.8 } });
  const tAt = (n: PhotoNote, i: number) => 6 + vd * (n.at ?? 0.3 + (i * 0.45) / Math.max(1, notes.length));
  const vAt = 6 + vd * 0.8;
  const vp = interpolate(frame, [vAt, vAt + 8], [0, 1], { ...clamp, easing: Easing.out(Easing.back(2.5)) });
  return (
    <AbsoluteFill>
      <Background bg={s.bg ?? "paper"} fallback="paper" />
      <div style={{ position: "absolute", left: 0, right: 0, top: TOP + 30, display: "flex", justifyContent: look.align === "left" ? "flex-start" : "center", paddingLeft: look.align === "left" ? 70 : 0 }}>
        <Kicker text={s.kicker ?? "Ngoài đời thực"} icon="eye" bg={tone.accent} ink={tone.accentInk} />
      </div>
      {s.title && <Title text={s.title} tone={tone} top={TOP + 110} size={80} />}
      <div style={{ position: "absolute", left: (W - box.w) / 2 - 14, top: y0, rotate: `${(1 - enter) * 8 - 1.2}deg`, scale: String(0.7 + 0.3 * enter), opacity: Math.min(1, enter * 1.5) }}>
        <PhotoCard src={s.photo} w={box.w} h={box.h} focus={s.focus} zoomAt={6 + vd * 0.35}>
          {pinned.map((n, i) => (
            <Ring key={i} n={n} t={interpolate(frame, [tAt(n, i), tAt(n, i) + 16], [0, 1], clamp)} w={box.w} h={box.h} color={n.ok === false ? RED : n.ok ? GREEN : look.accent} ink={n.ok === undefined ? look.accentInk : "#fff"} />
          ))}
        </PhotoCard>
        {s.verdict && vp > 0 && (
          <div style={{ position: "absolute", right: -10, top: -30, width: 130, height: 130, borderRadius: "50%", background: s.verdict === "good" ? GREEN : RED, border: "8px solid #fff", display: "flex", alignItems: "center", justifyContent: "center", scale: String(vp), rotate: "10deg", boxShadow: "0 12px 30px rgba(0,0,0,.35)" }}>
            <Ico name={s.verdict === "good" ? "check" : "x"} size={74} color="#fff" stroke={3.6} />
          </div>
        )}
      </div>
      {loose.length > 0 && (
        <div style={{ position: "absolute", left: 60, right: 60, top: bottom + 10, display: "flex", flexDirection: "column", alignItems: "center", gap: 18 }}>
          {loose.map((n, i) => (
            <Sticker key={i} n={n} i={i} t={interpolate(frame, [tAt(n, notes.indexOf(n)), tAt(n, notes.indexOf(n)) + 12], [0, 1], clamp)} />
          ))}
        </div>
      )}
      <Pop at={2} vol={0.3} />
      {notes.map((n, i) => <Pop key={i} at={tAt(n, i)} vol={0.3} />)}
      {s.verdict && <Pop at={vAt} vol={0.5} />}
      <Burst at={4} x={W / 2} y={y0 + box.h / 2} size={Math.max(420, box.w * 0.6)} seed="real" n={18} rays={false} sound="none" />
      {pinned.map((n, i) => <Burst key={`b${i}`} at={tAt(n, notes.indexOf(n)) + 8} x={(W - box.w) / 2 + (n.x ?? 0.5) * box.w} y={y0 + 14 + (n.y ?? 0.5) * box.h} size={240} n={14} rays={false} seed={`ring${i}`} vol={0.25} />)}
      {loose.map((n, i) => <Burst key={`l${i}`} at={tAt(n, notes.indexOf(n)) + 6} x={W / 2} y={bottom + 46 + i * 100} size={260} n={14} rays={false} seed={`st${i}`} vol={0.25} />)}
      {s.verdict && <Burst at={vAt + 3} x={(W + box.w) / 2 - 50} y={y0 + 30} size={380} seed="verdict" n={26} sound="boom" vol={0.4} />}
    </AbsoluteFill>
  );
};

// ---------- 12. Ghép ảnh ngoài đời: 2 đến 3 ảnh thật dán như ảnh in, mỗi ảnh một nhãn ----------
export const Collage: React.FC<SceneProps<CollageScene>> = ({ s, vd }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const look = useLook();
  const tone = useTone(s.bg, "blue");
  const seed = React.useContext(SeedContext);
  const info = React.useContext(PhotoInfoContext);
  const items = s.items.slice(0, 3);
  const n = items.length;
  const top = TOP + (s.title ? 230 : 120);
  const avail = BOTTOM - top - 50;
  const slot = avail / n;
  return (
    <AbsoluteFill>
      <Background bg={s.bg ?? "blue"} fallback="blue" />
      {s.kicker && (
        <div style={{ position: "absolute", left: 0, right: 0, top: TOP + 30, display: "flex", justifyContent: "center" }}>
          <Kicker text={s.kicker} icon="search" bg={tone.accent} ink={tone.accentInk} />
        </div>
      )}
      {s.title && <Title text={s.title} tone={tone} top={TOP + (s.kicker ? 110 : 30)} size={80} />}
      {items.map((it, i) => {
        const i0 = info[it.photo];
        const aspect = i0?.w && i0?.h ? i0.w / i0.h : 1.5;
        // Ảnh to, chồng lên nhau một phần như ảnh dán tường
        const maxW = n === 1 ? 900 : n === 2 ? 860 : 720;
        // Hai ảnh: xếp trên dưới, không chồng che nhau; ba ảnh: chồng một phần như ảnh dán tường
        const box = photoBox(aspect, maxW, n === 1 ? slot - 40 : n === 2 ? slot - 50 : slot * (aspect < 1 ? 1.5 : 1.25));
        const d = 4 + (i * vd * 0.7) / n;
        const p = spring({ frame: frame - d, fps, config: { damping: 13, stiffness: 150, mass: 0.7 } });
        const side = (i + seed) % 2 ? 1 : -1;
        // Nhãn rộng hơn ảnh dọc: giữ cả nhãn trong khung hình
        const half = Math.max(box.w / 2 + 12, ((it.label?.length ?? 0) * 27 + 80) / 2);
        const cx = Math.min(W - 40 - half, Math.max(40 + half, W / 2 + (n === 3 ? side * Math.max(0, W - box.w - 70) * 0.5 : side * Math.max(0, W - box.w - 70) * 0.25)));
        const cy = Math.min(BOTTOM - box.h / 2 - 20, Math.max(top + box.h / 2, top + slot * i + slot / 2));
        return (
          <div key={i} style={{ position: "absolute", left: cx - box.w / 2 - 12, top: cy - box.h / 2 - 12, rotate: `${side * (3 - 2 * p) + (1 - p) * side * 14}deg`, scale: String(0.4 + 0.6 * p), opacity: Math.min(1, p * 2), zIndex: n - i }}>
            <PhotoCard src={it.photo} w={box.w} h={box.h} border={12} />
            {it.label && (
              <div style={{ position: "absolute", left: "50%", translate: "-50% 0", bottom: -24, background: it.ok === false ? RED : it.ok ? GREEN : tone.accent, color: it.ok === undefined ? tone.accentInk : "#fff", ...headStyle(look), textTransform: "none", letterSpacing: 0, fontSize: 50, padding: "12px 28px 14px", borderRadius: look.radius > 16 ? 16 : 6, boxShadow: "0 10px 24px rgba(0,0,0,.3)", rotate: `${-side * 3}deg`, whiteSpace: "nowrap", display: "flex", alignItems: "center", gap: 10 }}>
                {it.ok !== undefined && <Ico name={it.ok ? "check" : "x"} size={36} color="#fff" stroke={3.4} />}
                {it.label}
              </div>
            )}
          </div>
        );
      })}
      {items.map((_, i) => <Pop key={i} at={4 + (i * vd * 0.7) / n} vol={0.3} />)}
      {items.map((_, i) => <Burst key={`b${i}`} at={10 + (i * vd * 0.7) / n} x={i % 2 ? 760 : 320} y={top + slot * i + slot / 2} size={300} n={16} seed={`col${i}`} vol={0.25} />)}
    </AbsoluteFill>
  );
};
