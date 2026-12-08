import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame } from "remotion";
import { Bus, Car, Coffee, Info, Mail, Phone, Plane, Utensils } from "lucide-react";
import { Pop } from "../artboard/steps";
import { BODY } from "../artboard/fonts";
import { PhotoCard, photoBox, usePhoto } from "./photo";
import { BOTTOM, clamp, type SceneProps, type SceneBase, TOP, W } from "./scenes";

// Cảnh "case study" kiểu bài phân tích thiết kế: nền trắng, chữ đen hiện dần từng dòng theo lời đọc
// (ý chính in đậm bằng *dấu sao*), bên dưới là tư liệu thật: lưới biểu tượng, ảnh chụp, hoặc cặp so sánh có nhãn.
//
// Biểu tượng trong lưới: "aiga/x.png" (ảnh trong public), "line:plane:1.5" (biểu tượng nét viền, độ dày nét),
// thêm "@0.7" ở cuối để đổi cỡ (dùng cho ví dụ "bộ lộn xộn").

export type CaseGrid = { icons: string[]; cols?: number; tile?: boolean; caption?: string };
export type CasePanel = CaseGrid & { label?: string; ok?: boolean };
export type CaseScene = SceneBase & {
  type: "case";
  kicker?: string;
  lines: string[];
  grid?: CaseGrid;
  photo?: string;
  focus?: { x: number; y: number; z?: number };
  pair?: CasePanel[];
  note?: string; // nhãn nhỏ dưới tư liệu
};

const INK = "#141414";
const MUTE = "#8A8A84";
const GREEN = "#16A34A";
const RED = "#E5383B";
const LINE: Record<string, React.FC<{ size: number; color: string; strokeWidth: number }>> = { plane: Plane, bus: Bus, car: Car, coffee: Coffee, info: Info, mail: Mail, phone: Phone, food: Utensils };

const Bold: React.FC<{ text: string }> = ({ text }) => (
  <>
    {text.split(/(\*[^*]+\*)/).map((p, i) =>
      p.startsWith("*") ? (
        <b key={i} style={{ fontWeight: 800 }}>
          {p.slice(1, -1)}
        </b>
      ) : (
        <span key={i}>{p}</span>
      ),
    )}
  </>
);

const Icon: React.FC<{ spec: string; size: number }> = ({ spec, size }) => {
  const [body, sc] = spec.split("@");
  const s = size * (sc ? parseFloat(sc) : 1);
  if (body.startsWith("line:")) {
    const [, name, stroke] = body.split(":");
    const Cmp = LINE[name] ?? Info;
    return <Cmp size={s} color={INK} strokeWidth={parseFloat(stroke || "2")} />;
  }
  return <Img src={staticFile(body)} style={{ width: s, height: s, objectFit: "contain" }} />;
};

const gridDims = (g: CaseGrid) => {
  const n = g.icons.length;
  const cols = g.cols ?? Math.min(n, n <= 4 ? n : n <= 9 ? 3 : 4);
  return { n, cols, rows: Math.ceil(n / cols), gap: n === 1 ? 0 : 22 };
};
const gridCell = (g: CaseGrid, w: number, h: number) => {
  const { cols, rows, gap } = gridDims(g);
  return Math.min(gridDims(g).n === 1 ? 820 : gridDims(g).n <= 3 ? 520 : 260, (w - gap * (cols - 1)) / cols, (h - gap * (rows - 1)) / rows);
};
const gridH = (g: CaseGrid, w: number, h: number) => {
  const { rows, gap } = gridDims(g);
  return rows * gridCell(g, w, h) + (rows - 1) * gap;
};

const Grid: React.FC<{ g: CaseGrid; w: number; h: number; at: number }> = ({ g, w, h, at }) => {
  const frame = useCurrentFrame();
  const { n, cols, gap } = gridDims(g);
  const cell = gridCell(g, w, h);
  const step = Math.min(5, 40 / n);
  if (n === 1 && !g.icons[0].startsWith("line:") && !g.icons[0].includes("@")) {
    // Một ảnh (logo, hộp sản phẩm): dùng hết bề ngang, không ép vào ô vuông
    const sp = spring({ frame: frame - at, fps: 30, config: { damping: 13, stiffness: 170, mass: 0.6 } });
    return <Img src={staticFile(g.icons[0])} style={{ width: w, height: cell, objectFit: "contain", scale: String(0.7 + 0.3 * sp), opacity: Math.min(1, sp * 1.4) }} />;
  }
  return (
    <div style={{ display: "grid", gridTemplateColumns: `repeat(${cols}, ${cell}px)`, gap, justifyContent: "center" }}>
      {g.icons.map((ic, i) => {
        const sp = spring({ frame: frame - at - i * step, fps: 30, config: { damping: 13, stiffness: 170, mass: 0.6 } });
        return (
          <div key={i} style={{ width: cell, height: cell, borderRadius: Math.min(26, cell * 0.12), background: g.tile === false ? "transparent" : "#F1F0EB", display: "flex", alignItems: "center", justifyContent: "center", scale: String(0.6 + 0.4 * sp), opacity: Math.min(1, sp * 1.4) }}>
            <Icon spec={ic} size={cell * (g.tile === false ? 0.92 : 0.66)} />
          </div>
        );
      })}
    </div>
  );
};

const Tag: React.FC<{ text: string; ok?: boolean }> = ({ text, ok }) => (
  <div style={{ position: "absolute", left: 18, bottom: 18, background: ok === undefined ? INK : ok ? GREEN : RED, color: "#fff", fontFamily: BODY, fontWeight: 800, fontSize: 40, padding: "6px 22px 8px", borderRadius: 10, letterSpacing: 1, boxShadow: "0 6px 16px rgba(0,0,0,.2)" }}>{text}</div>
);

// Ước lượng số dòng khi chữ tự xuống dòng (cỡ 62, bề rộng 920)
const wrapRows = (t: string) => Math.max(1, Math.ceil(t.replace(/\*/g, "").length / 23));

export const Case: React.FC<SceneProps<CaseScene>> = ({ s, vd }) => {
  const frame = useCurrentFrame();
  const { aspect: a0 } = usePhoto(s.photo ?? "");
  const total = s.lines.reduce((a, l) => a + l.length, 0) || 1;
  let acc = 0;
  const starts = s.lines.map((l) => {
    const t = 4 + vd * 0.92 * (acc / total);
    acc += l.length;
    return t;
  });
  const FS = 68;
  const LH = 1.3;
  const kH = s.kicker ? 70 : 0;
  const textH = s.lines.reduce((a, l) => a + wrapRows(l), 0) * FS * LH + (s.lines.length - 1) * 10;
  const mW = W - 140;
  const avail = BOTTOM - TOP - 60 - kH - textH - 70 - (s.note ? 90 : 0);
  const PANEL = Math.min((s.pair?.length ?? 1) === 1 ? 660 : 520, (avail - 40) / Math.max(1, s.pair?.length ?? 1));
  const photoB = s.photo ? photoBox(Math.min(1.4, Math.max(0.8, a0)), mW, Math.min(avail, 1000) - 28) : null;
  const mH = s.photo && photoB ? photoB.h + 28 : s.pair ? s.pair.length * PANEL + (s.pair.length - 1) * 40 : s.grid ? gridH(s.grid, mW, Math.min(avail, 1000)) : 0;
  // Cả khối (chữ + tư liệu) đặt giữa màn hình theo chiều dọc
  const groupH = kH + textH + 70 + mH + (s.note ? 90 : 0);
  const y0 = Math.max(TOP + 40, TOP + (BOTTOM - TOP - groupH) / 2 - 20);
  const textTop = y0 + kH;
  const mTop = textTop + textH + 70;
  const mBottom = mTop + mH;
  const mAt = 6 + Math.min(vd * 0.25, 30);
  const enter = spring({ frame: frame - mAt, fps: 30, config: { damping: 15, stiffness: 120, mass: 0.8 } });

  let media: React.ReactNode = null;
  if (s.photo) {
    const box = photoB!;
    media = (
      <div style={{ opacity: Math.min(1, enter * 1.5), translate: `0 ${(1 - enter) * 40}px` }}>
        <PhotoCard src={s.photo} w={box.w} h={box.h} focus={s.focus} zoomAt={mAt} />
      </div>
    );
  } else if (s.pair) {
    const ph = PANEL;
    media = (
      <div style={{ display: "flex", flexDirection: "column", gap: 40, alignItems: "center" }}>
        {s.pair.map((p, i) => {
          const at = mAt + i * Math.max(20, vd * 0.35);
          const sp = spring({ frame: frame - at, fps: 30, config: { damping: 15, stiffness: 120, mass: 0.8 } });
          return (
            <div key={i} style={{ position: "relative", width: mW, height: ph, borderRadius: 28, background: "#fff", border: `4px solid ${p.ok === undefined ? "#E4E3DD" : p.ok ? GREEN : RED}`, boxShadow: "0 18px 40px rgba(0,0,0,.10)", display: "flex", alignItems: "center", justifyContent: "center", opacity: Math.min(1, sp * 1.5), translate: `0 ${(1 - sp) * 40}px` }}>
              <div style={{ marginTop: -30 }}>
                <Grid g={{ ...p, tile: p.tile ?? false }} w={mW - 160} h={ph - 90} at={at} />
              </div>
              {p.label && <Tag text={p.label} ok={p.ok} />}
            </div>
          );
        })}
      </div>
    );
  } else if (s.grid) {
    media = <Grid g={s.grid} w={mW} h={Math.min(avail, 1000)} at={mAt} />;
  }

  return (
    <AbsoluteFill style={{ background: "#FFFFFF" }}>
      {s.kicker && (
        <div style={{ position: "absolute", left: 70, top: y0, fontFamily: BODY, fontWeight: 700, fontSize: 34, letterSpacing: 4, color: MUTE, textTransform: "uppercase" }}>{s.kicker}</div>
      )}
      <div style={{ position: "absolute", left: 70, right: 90, top: textTop, display: "flex", flexDirection: "column", gap: 14 }}>
        {s.lines.map((l, i) => {
          const t = interpolate(frame, [starts[i], starts[i] + 10], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
          return (
            <div key={i} style={{ fontFamily: BODY, fontWeight: 400, fontSize: FS, lineHeight: LH, color: INK, opacity: t, translate: `0 ${(1 - t) * 18}px` }}>
              <Bold text={l} />
            </div>
          );
        })}
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: mTop, height: mH, display: "flex", alignItems: "center", justifyContent: "center" }}>{media}</div>
      {s.note && (
        <div style={{ position: "absolute", left: 70, right: 70, top: mBottom + 24, textAlign: "center", fontFamily: BODY, fontWeight: 600, fontSize: 40, color: MUTE, opacity: interpolate(frame, [mAt + 20, mAt + 32], [0, 1], clamp) }}>{s.note}</div>
      )}
      {starts.map((t, i) => <Pop key={i} at={t} vol={0.18} />)}
    </AbsoluteFill>
  );
};
