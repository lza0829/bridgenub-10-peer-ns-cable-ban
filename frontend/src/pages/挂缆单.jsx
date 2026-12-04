import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { 取, 发 } from "../api.js";

function 灯芯({ 灯 }) {
  if (灯 === "绿") return <span className="灯 灯绿" data-testid="挂缆单绿灯" aria-label="绿灯" />;
  if (灯 === "红") return <span className="灯 灯红" aria-label="红灯" />;
  if (灯 === "留") return <span className="灯 灯留" aria-label="留料" />;
  return <span className="空">{灯 || "—"}</span>;
}

export default function 挂缆单() {
  const [rows, setRows] = useState([]);
  const [错, set错] = useState("");
  const [点验, set点验] = useState(null);
  const 刷新 = async () => {
    set错("");
    try { setRows(await 取("/挂缆单")); } catch (e) { set错(String(e.message || e)); }
  };
  useEffect(() => { 刷新(); }, []);
  const 最新 = rows.find((r) => r.态 === "挂" || r.态 === "忙");
  const 点验绿灯 = async (缆号) => {
    set错("");
    try { set点验(await 取(`/邻域挂缆/点验?缆号=${encodeURIComponent(缆号)}`)); }
    catch (e) { set错(String(e.message || e)); }
  };
  return (
    <div className="卡">
      <h2>挂缆单</h2>
      <p>口挂入桥；占忙后再强拆应落拆缆账。本域挂缆行的域前缀徽只读（服务器核回，禁止本地加减），绿灯可点验域护照三元组。</p>
      <div className="钮行">
        <button className="主" onClick={async () => { try { await 发("/挂缆入桥", {}); await 刷新(); } catch (e) { set错(String(e.message || e)); } }}>挂缆入桥</button>
        <button className="次主" disabled={!最新} onClick={async () => { try { await 发("/占忙点", { 缆号: 最新.缆号 }); await 刷新(); } catch (e) { set错(String(e.message || e)); } }}>占忙点</button>
        <button disabled={!最新} onClick={async () => { try { await 发("/强拆挂缆", { 缆号: 最新.缆号 }); await 刷新(); } catch (e) { set错(String(e.message || e)); } }}>强拆</button>
        <button onClick={刷新}>刷新</button>
        <Link className="钮 次主 链接钮" to="/邻域挂缆">去邻域挂缆窗 →</Link>
      </div>
      {错 && <p className="错" data-testid="挂缆单错误">{错}</p>}
      {点验 && (
        <div className={`点验盒 ${点验.核位 === "通过" ? "果绿" : "果红"}`} data-testid="挂缆单点验盒">
          <灯芯 灯={点验.灯} />
          <div>
            <b>绿灯点验：{点验.核位}</b>
            <span>缆 {点验.缆号} ｜ 域号 {点验.域号} ｜ 桥号 {点验.桥号} ｜ 域前缀 {点验.域前缀} ｜ 护照 {点验.护照号 || "无"}（{点验.护照态}，通道 {点验.持道 || "—"}）</span>
          </div>
          <button onClick={() => set点验(null)}>收起</button>
        </div>
      )}
      <div className="表壳">
        <table data-testid="挂缆单表">
          <thead>
            <tr>
              <th>缆号</th><th>口名</th><th>桥号</th><th>域号</th>
              <th>域前缀徽</th><th>护照号</th><th>料头</th><th>态</th><th>灯</th><th>点验</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && <tr><td colSpan={10} className="空">暂无挂缆单</td></tr>}
            {rows.map((r) => (
              <tr key={r.缆号} className={(r.域前缀 || "").includes("域乙") ? "串单险行" : ""}>
                <td><code>{r.缆号}</code></td>
                <td>{r.口名}</td>
                <td><code>{r.桥号}</code></td>
                <td><span className="域徽">{r.域号 || "—"}</span></td>
                <td><span className="域徽" title="服务器核回，只读">{r.域前缀 || r.域号 || "—"}</span></td>
                <td>{r.护照号 ? <code>{r.护照号}</code> : (r.灯 === "绿" ? <span className="空">桥列持照</span> : <span className="空">—</span>)}</td>
                <td>{r.料头 || "—"}</td>
                <td>{r.态}</td>
                <td>{r.灯 ? <灯芯 灯={r.灯} /> : <span className="空">—</span>}</td>
                <td>{r.灯 === "绿"
                  ? <button className="小点验" data-testid={`挂缆单绿灯点验-${r.缆号}`} onClick={() => 点验绿灯(r.缆号)}>点验</button>
                  : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
