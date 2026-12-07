import React from "react";
import { Easing, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { useLook } from "./looks";

// Ảnh chụp thật trong video Studio: kích thước gốc + dòng ghi công (autopost/photos.py ghi vào "photoInfo"),
// khung ảnh in viền trắng có chuyển động chậm.
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export type PhotoInfo = Record<string, { w?: number; h?: number; credit?: string }>;
export const PhotoInfoContext = React.createContext<PhotoInfo>({});
export const usePhoto = (src?: string) => {
  const info = React.useContext(PhotoInfoContext);
  const i = (src && info[src]) || {};
  return { aspect: i.w && i.h ? i.w / i.h : 1.5, credit: i.credit ?? "" };
};

// Ghi công tác giả ảnh (bắt buộc với ảnh CC BY / BY-SA)
export const Credit: React.FC<{ text?: string; style?: React.CSSProperties; dark?: boolean }> = ({ text, style, dark }) =>
  text ? (
    <div style={{ position: "absolute", fontFamily: "'Be Vietnam Pro', sans-serif", fontWeight: 500, fontSize: 19, color: dark ? "rgba(0,0,0,.55)" : "rgba(255,255,255,.85)", textShadow: dark ? "none" : "0 1px 3px rgba(0,0,0,.6)", whiteSpace: "nowrap", ...style }}>{text}</div>
  ) : null;

// Kích thước ảnh vừa khung (rộng tối đa maxW, cao tối đa maxH), giữ đúng tỷ lệ ảnh gốc
export const photoBox = (aspect: number, maxW: number, maxH: number) => {
  let w = maxW;
  let h = w / aspect;
  if (h > maxH) {
    h = maxH;
    w = h * aspect;
  }
  return { w, h };
};

// Ảnh in khung trắng, bo góc theo phong cách, zoom chậm về điểm `focus`
export const PhotoCard: React.FC<{ src: string; w: number; h: number; border?: number; focus?: { x: number; y: number; z?: number }; zoomAt?: number; children?: React.ReactNode; style?: React.CSSProperties }> = ({ src, w, h, border = 14, focus, zoomAt = 0, children, style }) => {
  const { credit } = usePhoto(src);
  const frame = useCurrentFrame();
  const look = useLook();
  const fx = focus?.x ?? 0.5;
  const fy = focus?.y ?? 0.5;
  const zt = focus?.z ? interpolate(frame, [zoomAt, zoomAt + 24], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) }) : 0;
  const z = 1.04 + frame * 0.0009 + ((focus?.z ?? 1) - 1) * zt;
  return (
    <div style={{ position: "relative", width: w + border * 2, height: h + border * 2, background: "#fff", padding: border, borderRadius: Math.min(look.radius, 26) + 4, boxShadow: "0 30px 60px rgba(0,0,0,.28), 0 6px 14px rgba(0,0,0,.15)", ...style }}>
      <div style={{ position: "relative", width: w, height: h, overflow: "hidden", borderRadius: Math.min(look.radius, 26) }}>
        <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: `${fx * 100}% ${fy * 100}%`, transformOrigin: `${fx * 100}% ${fy * 100}%`, scale: String(z) }} />
        {children}
        {/* Ghi công tác giả nằm trong góc ảnh, không chiếm chỗ của phụ đề */}
        <Credit text={credit} style={{ right: 12, bottom: 8, fontSize: 16, maxWidth: w - 24, overflow: "hidden", textOverflow: "ellipsis" }} />
      </div>
    </div>
  );
};

