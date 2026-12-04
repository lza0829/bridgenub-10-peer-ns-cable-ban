const 基 = "/api";

export async function 取(path) {
  const r = await fetch(基 + path);
  const t = await r.text();
  let data;
  try {
    data = t ? JSON.parse(t) : {};
  } catch {
    data = { raw: t };
  }
  if (!r.ok) {
    const 详情 = data && (data.消息 || data.detail);
    const 码 = data && data.错码 ? `［${data.错码}］` : "";
    throw new Error(码 + (详情 || t || r.statusText));
  }
  return data;
}

export async function 发(path, body = {}) {
  const r = await fetch(基 + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const t = await r.text();
  let data;
  try {
    data = t ? JSON.parse(t) : {};
  } catch {
    data = { raw: t };
  }
  if (!r.ok) {
    const 详情 = data && (data.消息 || data.detail);
    const 码 = data && data.错码 ? `［${data.错码}］` : "";
    throw new Error(码 + (详情 || t || r.statusText));
  }
  return data;
}
