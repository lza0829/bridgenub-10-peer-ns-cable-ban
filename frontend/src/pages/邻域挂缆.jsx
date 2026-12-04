import React, { useEffect, useState } from "react";
import { 取, 发 } from "../api.js";

function 灯芯({ 灯, testid }) {
  const cls = 灯 === "绿" ? "灯绿" : 灯 === "红" ? "灯红" : "灯留";
  return <span className={`灯 ${cls}`} data-testid={testid || "状态灯"} aria-label={`状态灯：${灯}`} />;
}

function 域徽({ 域号, title }) {
  // 域前缀徽：只展示服务器核回值，本地不加/不减、不可编辑
  return <span className="域徽" title={title || "域前缀由服务器核回，禁止本地加减"}>{域号 || "—"}</span>;
}

export default function 邻域挂缆() {
  const [盘, set盘] = useState(null);
  const [对端, set对端] = useState([]);
  const [目标桥, set目标桥] = useState("FOREIGN-BR");
  const [口名, set口名] = useState("");
  const [日志域, set日志域] = useState("");
  const [抽照号, set抽照号] = useState("");
  const [错, set错] = useState("");
  const [讯, set讯] = useState("");
  const [结果, set结果] = useState(null);
  const [点验, set点验] = useState(null);
  const [忙, set忙] = useState(false);

  const 全刷 = async () => {
    const [面, 对, 缆, 桥, 域] = await Promise.all([
      取("/邻域挂缆/盘面"),
      取("/对端口"),
      取("/挂缆单"),
      取("/桥盘台"),
      取("/网域袋"),
    ]);
    set盘(面);
    set对端(对);
    return { 面, 缆, 桥, 域 };
  };

  const 刷日志 = async (域 = 日志域) => {
    const q = 域 ? `?域号=${encodeURIComponent(域)}` : "";
    const r = await 取(`/邻串日志${q}`);
    set盘((p) => (p ? { ...p, 邻串日志: r.行 } : p));
  };

  useEffect(() => {
    全刷().catch((e) => set错(String(e.message || e)));
  }, []);

  useEffect(() => {
    刷日志(日志域).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [日志域]);

  const 执行 = async (标签, path, body, 挂果 = false) => {
    set错("");
    set讯("");
    set点验(null);
    set结果(null);
    set忙(true);
    try {
      const data = await 发(path, body || {});
      if (挂果) set结果({ 钮: 标签, ...data });
      set讯(`${标签}完成：灯=${data.灯 || "—"}${data.错码 ? `／${data.错码}` : ""}`);
      await 全刷();
      await 刷日志();
    } catch (e) {
      const msg = String(e.message || e);
      set错(msg);
      if (挂果) set结果({ 钮: 标签, ok: false, 灯: "红", 消息: msg });
      await 全刷().catch(() => {});
      await 刷日志().catch(() => {});
    } finally {
      set忙(false);
    }
  };

  const 点验绿灯 = async (缆号) => {
    set错("");
    try {
      const v = await 取(`/邻域挂缆/点验?缆号=${encodeURIComponent(缆号)}`);
      set点验(v);
    } catch (e) {
      set错(String(e.message || e));
    }
  };

  const 选中桥 = (盘?.桥盘台 || []).find((b) => b.桥号 === 目标桥);
  const 日志下载href = `/api/邻串日志/下载${日志域 ? `?域号=${encodeURIComponent(日志域)}` : ""}`;

  return (
    <div className="卡 邻串页">
      <h2>邻域挂缆禁串 · 域护照</h2>
      <p>
        挂缆目标只收「跨桥选目标」：料头写死 <code>FOREIGN-BR</code>（邻域桥，属域乙），
        本域可挂桥预置 <code>LOCAL-BR</code>（属域甲）。本域挂必须桥域=本域且核回域护照
        （域号/桥号/护照号）；邻域桥无照挂缆一律红闭，绝不串进本域挂缆单。
      </p>

      <div className="钮行">
        <button className="主" data-testid="布场钮" disabled={忙}
          onClick={() => 执行("演示布场", "/邻域挂缆/布场", {})}>演示布场（本邻标准场）</button>
        <button onClick={() => 全刷().then(() => 刷日志()).catch((e) => set错(String(e.message)))}>全部刷新</button>
        <span className="计数签" data-testid="本域计数">本域挂缆单计数：<b>{盘?.本域挂缆数 ?? "—"}</b></span>
        <span className="计数签">邻域留料：<b>{盘?.邻域料数 ?? "—"}</b></span>
      </div>
      {错 && <p className="错" data-testid="错误条">{错}</p>}
      {讯 && <p className="讯">{讯}</p>}

      {/* 挂缆目标：跨桥选目标 + 同窗两钮 */}
      <section className="挂控" data-testid="挂缆控制台">
        <div className="挂控行">
          <label className="字段">
            <span>挂缆目标（跨桥选桥 · 料头）</span>
            <select data-testid="挂缆目标选择" value={目标桥} onChange={(e) => set目标桥(e.target.value)}>
              {(盘?.桥盘台 || []).map((b) => (
                <option key={b.桥号} value={b.桥号}>
                  {b.桥号} ｜ {b.名} ｜ 所属域 {b.所属域} ｜ {b.态}
                </option>
              ))}
            </select>
          </label>
          <label className="字段 口字段">
            <span>挂端口（可粘贴口名，仅作端口，不进料名）</span>
            <input
              data-testid="贴口名输入"
              value={口名}
              onChange={(e) => set口名(e.target.value)}
              placeholder="留空取桥所属域默认端；剪贴板贴口名也行"
              list="对端口名"
            />
            <datalist id="对端口名">
              {对端.flatMap((p) => [p.甲端, p.乙端]).filter(Boolean).map((n) => (
                <option key={n} value={n} />
              ))}
            </datalist>
          </label>
        </div>
        <div className="钮行 双钮行">
          <button className="绿钮" data-testid="本域挂钮" disabled={忙}
            onClick={() => 执行("本域挂", "/邻域挂缆/本域挂", { 桥号: 目标桥, 口名, 护照号: "" }, true)}>
            本域挂（桥域须=域甲＋域护照）
          </button>
          <button className="红钮" data-testid="邻域挂钮" disabled={忙}
            onClick={() => 执行("邻域挂", "/邻域挂缆/邻域挂", { 桥号: 目标桥, 口名, 护照号: "" }, true)}>
            邻域挂（FOREIGN-BR 缺照整拒）
          </button>
        </div>

        {结果 && (
          <div className={`挂果 ${结果.灯 === "绿" ? "果绿" : 结果.灯 === "红" ? "果红" : "果留"}`}
               data-testid="挂缆结果">
            <灯芯 灯={结果.灯} />
            <div className="挂果文">
              <b data-testid="挂缆灯文">{结果.钮} · 灯={结果.灯}</b>
              {结果.错码 && <span className="错码签" data-testid="结果错码">{结果.错码}</span>}
              <span className="挂果消息">{结果.消息 || (结果.核回 ? `核回 ${结果.核回.域号}/${结果.核回.桥号}/${结果.核回.护照号}` : "")}</span>
              {结果.核回 && (
                <code className="护照核回" data-testid="结果核回">
                  域护照核回：{结果.核回.域号} ／ {结果.核回.桥号} ／ {结果.核回.护照号}
                </code>
              )}
            </div>
            {结果.灯 === "绿" && 结果.缆号 && (
              <button className="小点验" data-testid="绿灯点验钮" onClick={() => 点验绿灯(结果.缆号)}>
                点验绿灯
              </button>
            )}
          </div>
        )}
        {点验 && (
          <div className={`点验盒 ${点验.核位 === "通过" ? "果绿" : "果红"}`} data-testid="点验盒">
            <灯芯 灯={点验.灯} testid="点验灯" />
            <div>
              <b>绿灯点验：{点验.核位}</b>
              <span>缆 {点验.缆号} ｜ 域号 {点验.域号} ｜ 桥号 {点验.桥号} ｜ 域前缀 {点验.域前缀} ｜ 护照 {点验.护照号 || "无"}（{点验.护照态}，通道 {点验.持道 || "—"}）</span>
            </div>
          </div>
        )}
      </section>

      {/* 域护照操作：服务端签发，护照号禁止手改 */}
      <section className="护照控" data-testid="护照操作区">
        <h3>域护照（前缀「域照」· 服务端签发 · 禁止手改）</h3>
        <div className="钮行">
          <button className="次主" disabled={忙 || !选中桥}
            onClick={() => 执行("签发桥列照", "/邻域挂缆/签发域照",
              { 域号: 选中桥?.所属域 || "", 桥号: 目标桥, 持道: "列" })}>
            签发域照·桥盘台域列持照
          </button>
          <button className="次主" disabled={忙 || !选中桥}
            onClick={() => 执行("签发单照", "/邻域挂缆/签发域照",
              { 域号: 选中桥?.所属域 || "", 桥号: 目标桥, 持道: "单" })}>
            签发域照·挂缆单侧持照
          </button>
          <select value={抽照号} onChange={(e) => set抽照号(e.target.value)} data-testid="抽照选择">
            <option value="">选择护照号…</option>
            {(盘?.域护照 || []).map((p) => (
              <option key={p.护照号} value={p.护照号}>
                {p.护照号}（{p.域号}/{p.桥号}/{p.持道}/{p.态}）
              </option>
            ))}
          </select>
          <button disabled={忙 || !抽照号}
            onClick={() => 执行("抽护照", "/邻域挂缆/抽域照", { 护照号: 抽照号 })}>
            抽回护照
          </button>
          <button disabled={忙}
            onClick={() => 执行("造半截照", "/邻域挂缆/造半截照",
              { 域号: 选中桥?.所属域 || "", 桥号: 目标桥, 入列: true })}>
            演练：写半截域照（入列）
          </button>
          <button className="清残钮" data-testid="清残钮" disabled={忙}
            onClick={() => 执行("清残", "/邻域挂缆/清残", {})}>
            半截域照清残（单独绿）
          </button>
        </div>
        <p className="提示">权威只留一条通道：挂缆单侧持照 或 桥盘台域列持照；单与列双写即错。半截/已抽护照不得拉起假绿。</p>
      </section>

      {/* 桥盘台域列与护照域号同屏 */}
      <h3>桥盘台域列 × 域护照域号（同屏核）</h3>
      <div className="表壳" data-testid="桥盘台域列表">
        <table>
          <thead>
            <tr><th>桥号（料头）</th><th>名</th><th>所属域（域列）</th><th>态</th><th>桥列护照号</th><th>护照域号</th><th>护照态</th><th>有效</th></tr>
          </thead>
          <tbody>
            {(盘?.桥盘台 || []).map((b) => (
              <tr key={b.桥号} className={b.桥号 === 目标桥 ? "选中行" : ""} data-testid={`桥行-${b.桥号}`}>
                <td><code>{b.桥号}</code></td>
                <td>{b.名}</td>
                <td><域徽 域号={b.所属域} /></td>
                <td>{b.态}</td>
                <td className="护照格">{b.护照号 ? <code data-testid={`桥照-${b.桥号}`}>{b.护照号}</code> : <span className="空">无</span>}</td>
                <td>{b.护照域号 ? <域徽 域号={b.护照域号} title="护照上核回的域号，应与所属域一致" /> : <span className="空">—</span>}</td>
                <td>{b.护照态 || "—"}</td>
                <td>{b.护照有效 ? <span className="过">有效绿</span> : <span className="漂">无效</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* 域护照栏：只读 */}
      <h3>域护照栏（只读 · 禁止手改）</h3>
      <div className="表壳" data-testid="域护照栏">
        <table>
          <thead>
            <tr><th>护照号（域照前缀）</th><th>域号</th><th>桥号</th><th>持道</th><th>态</th><th>程段</th><th>回绑缆号</th><th>发时</th></tr>
          </thead>
          <tbody>
            {(盘?.域护照 || []).length === 0 && <tr><td colSpan={8} className="空">暂无域护照（先签发）</td></tr>}
            {(盘?.域护照 || []).map((p) => (
              <tr key={p.护照号} className={p.态 === "半" ? "残照行" : p.态 === "抽" ? "抽照行" : ""}>
                <td><code className="护照号只读">{p.护照号}</code></td>
                <td><域徽 域号={p.域号} /></td>
                <td><code>{p.桥号}</code></td>
                <td>{p.持道 === "单" ? "挂缆单侧" : "桥盘台域列"}</td>
                <td>{p.态}</td>
                <td>{p.程段}</td>
                <td>{p.缆号 || "—"}</td>
                <td>{p.发时}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* 本域挂缆单：域前缀徽 + 绿灯可点验 */}
      <h3>本域挂缆单（域前缀不得出现邻域号）</h3>
      <div className="表壳" data-testid="本域挂缆单表">
        <table>
          <thead>
            <tr><th>缆号</th><th>口名</th><th>桥号</th><th>域号</th><th>域前缀徽</th><th>护照号</th><th>料头</th><th>灯</th><th>点验</th></tr>
          </thead>
          <tbody>
            {(盘?.挂缆单 || []).length === 0 && <tr><td colSpan={9} className="空">暂无挂缆单</td></tr>}
            {(盘?.挂缆单 || []).map((r) => (
              <tr key={r.缆号} className={r.域号 === "域乙" || (r.域前缀 || "").includes("域乙") ? "串单险行" : ""}>
                <td><code>{r.缆号}</code></td>
                <td>{r.口名}</td>
                <td><code>{r.桥号}</code></td>
                <td><域徽 域号={r.域号} /></td>
                <td><域徽 域号={r.域前缀 || r.域号} title="挂缆行前缀；本域单不得出现邻域号" /></td>
                <td>{r.护照号 ? <code>{r.护照号}</code> : (r.护照号 === "" && r.灯 === "绿" ? <span className="空">桥列持照</span> : <span className="空">—</span>)}</td>
                <td>{r.料头 || "—"}</td>
                <td>{r.灯 === "绿" ? <灯芯 灯="绿" testid={`缆灯-${r.缆号}`} /> : <span className="空">{r.灯 || "—"}</span>}</td>
                <td>{r.灯 === "绿"
                  ? <button className="小点验" data-testid={`缆点验-${r.缆号}`} onClick={() => 点验绿灯(r.缆号)}>点验</button>
                  : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* 邻串日志：键 foreign-ns-cable，按域号过滤 + 下载 */}
      <h3>邻串日志（键 <code>foreign-ns-cable</code> · 按域号过滤下载）</h3>
      <div className="钮行">
        <label className="字段  inline">
          <span>域号过滤</span>
          <select value={日志域} onChange={(e) => set日志域(e.target.value)} data-testid="日志域过滤">
            <option value="">全部域</option>
            {(盘?.网域袋 || []).map((d) => <option key={d.域号} value={d.域号}>{d.域号}（{d.名}）</option>)}
          </select>
        </label>
        <a className="钮 下载钮" href={日志下载href} data-testid="日志下载">下载过滤日志(JSON)</a>
      </div>
      <div className="表壳" data-testid="邻串日志表">
        <table>
          <thead>
            <tr><th>记时</th><th>键</th><th>域号</th><th>桥号</th><th>料头</th><th>事件</th><th>错码</th><th>详情</th></tr>
          </thead>
          <tbody>
            {(盘?.邻串日志 || []).length === 0 && <tr><td colSpan={8} className="空">暂无邻串日志</td></tr>}
            {(盘?.邻串日志 || []).map((x) => (
              <tr key={x.日志号}>
                <td>{x.记时}</td><td><code>{x.键}</code></td>
                <td><域徽 域号={x.域号} /></td><td><code>{x.桥号}</code></td>
                <td>{x.料头}</td><td>{x.事件}</td><td><span className={x.错码 ? "错码签" : ""}>{x.错码 || "—"}</span></td>
                <td className="详情格">{x.详情}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* 料袋 */}
      <h3>料袋（跨桥选目标才收料；贴口名那条不进料名）</h3>
      <div className="料袋格">
        {(["ns_cable_ok", "ns_cable_foreign"]).map((袋) => (
          <div className="料袋卡" key={袋} data-testid={`料袋-${袋}`}>
            <h4>📦 {袋}（{(盘?.料袋记录?.[袋] || []).length} 份）</h4>
            <ul>
              {(盘?.料袋记录?.[袋] || []).map((r) => (
                <li key={r.料号} data-testid={`料-${r.料号}`}>
                  <code>{r._文件}</code> ｜ 料头 <b>{r.料头}</b> ｜ 域 {r.域号} ｜
                  灯 {r.灯 || "—"} ｜ {r.结果 || r.流向 || ""} {r.错码 ? `｜${r.错码}` : ""}
                </li>
              ))}
              {(盘?.料袋记录?.[袋] || []).length === 0 && <li className="空">空袋</li>}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
