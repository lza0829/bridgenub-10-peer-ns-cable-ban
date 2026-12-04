import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";

function 是无(v) {
  return v === true ? <span className="过">有</span> : <span className="空">无</span>;
}

export default function 桥纽核() {
  const [核, set核] = useState(null);
  const [错, set错] = useState("");
  const 刷新 = async () => {
    set错("");
    try { set核(await 取("/桥纽核")); } catch (e) { set错(String(e.message || e)); }
  };
  useEffect(() => { 刷新(); }, []);
  return (
    <div className="卡">
      <h2>桥纽核</h2>
      <p>域 / 对端 / 桥 / 挂缆同票核对；逐缆核回域号、护照有无、挂缆域前缀，逐桥核回域列与护照域号。</p>
      <div className="钮行"><button className="主" onClick={刷新}>再核</button></div>
      {错 && <p className="错">{错}</p>}
      {核 && (
        <>
          <p className={核.核对位 === "通过" ? "过" : "漂"} data-testid="桥纽核核对位">核对位：{核.核对位}</p>
          {核.问题?.length > 0 && (
            <ul data-testid="桥纽核问题">{核.问题.map((x, i) => <li key={i}>{x}</li>)}</ul>
          )}
          <div className="格" style={{ marginTop: 12 }}>
            {Object.entries(核.总览 || {}).map(([k, v]) => (
              <div className="项" key={k}><span>{k}</span><b>{v}</b></div>
            ))}
          </div>

          <h3 style={{ margin: "20px 0 8px", fontSize: 15 }}>逐缆核回（域号 · 护照有无 · 挂缆域前缀）</h3>
          <div className="表壳" data-testid="桥纽核缆回">
            <table>
              <thead>
                <tr>
                  <th>缆号</th><th>域号</th><th>桥号</th><th>挂缆域前缀</th><th>口名</th>
                  <th>护照有无</th><th>护照号</th><th>持道</th><th>单与列双写</th><th>灯</th>
                </tr>
              </thead>
              <tbody>
                {(核.核回 || []).length === 0 && <tr><td colSpan={10} className="空">暂无挂缆核回</td></tr>}
                {(核.核回 || []).map((x) => (
                  <tr key={x.缆号} className={(x.挂缆域前缀 || "").includes("域乙") ? "串单险行" : ""} data-testid={`核回缆-${x.缆号}`}>
                    <td><code>{x.缆号}</code></td>
                    <td><span className="域徽">{x.域号 || "—"}</span></td>
                    <td><code>{x.桥号}</code></td>
                    <td><span className="域徽">{x.挂缆域前缀 || "—"}</span></td>
                    <td>{x.口名}</td>
                    <td>{是无(x.护照有无)}</td>
                    <td>{x.护照号 ? <code>{x.护照号}</code> : <span className="空">—</span>}</td>
                    <td>{x.持道 || "—"}</td>
                    <td>{x.单与列双写 ? <span className="错码签">双写</span> : <span className="过">否</span>}</td>
                    <td>{x.灯 === "绿" ? <span className="灯 灯绿" /> : <span className="空">{x.灯 || "—"}</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h3 style={{ margin: "20px 0 8px", fontSize: 15 }}>逐桥核回（桥域 · 域列护照 · 护照域号）</h3>
          <div className="表壳" data-testid="桥纽核桥回">
            <table>
              <thead>
                <tr><th>桥号</th><th>所属域</th><th>护照有无</th><th>桥列护照号</th><th>护照域号</th><th>护照态</th></tr>
              </thead>
              <tbody>
                {(核.桥核回 || []).length === 0 && <tr><td colSpan={6} className="空">暂无桥核回</td></tr>}
                {(核.桥核回 || []).map((x) => (
                  <tr key={x.桥号} data-testid={`核回桥-${x.桥号}`}>
                    <td><code>{x.桥号}</code></td>
                    <td><span className="域徽">{x.域号 || "—"}</span></td>
                    <td>{是无(x.护照有无)}</td>
                    <td>{x.护照号 ? <code>{x.护照号}</code> : <span className="空">无</span>}</td>
                    <td>{x.护照域号 ? <span className="域徽">{x.护照域号}</span> : <span className="空">—</span>}</td>
                    <td>{x.护照态 || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
