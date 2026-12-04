# -*- coding: utf-8 -*-
"""验收：本域挂绿。

覆盖题面「本域挂要成功」的全部硬条件：
- 料头写死 FOREIGN-BR（邻域桥，属域乙），本域可挂桥预置 LOCAL-BR（属域甲）；
- 本域挂成功必须目标桥所属域 == 本域，且核回域护照三元组（域号/桥号/护照号）；
- 护照前缀「域照」、服务端签发、禁止手改；
- 权威单通道：挂缆单侧持照 或 桥盘台域列持照，单与列双写即错；
- 本域挂缆单域前缀只许是域甲，不得出现邻域号；邻域护照不得抬高本域计数；
- 本域挂绿灯可点验（/邻域挂缆/点验 + /桥纽核 核回）；
- 料只收跨桥选目标（料头=桥号），剪贴板贴口名只作端口、不进料名；
- 挂缆单、桥盘台域列、网域袋/盘面一起刷新。
"""
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("数据目录", str(Path(__file__).resolve().parent / "_testdata_本域挂绿"))

from app.main import app  # noqa: E402
from app import seed  # noqa: E402
import app.db as dbmod  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("数据目录", str(tmp_path))
    monkeypatch.setenv("料袋目录", str(tmp_path / "料袋"))
    dbmod.数据目录 = Path(tmp_path)
    dbmod.库路径 = Path(tmp_path) / "桥纽.db"
    seed.初始化库()
    return TestClient(app)


def 布场(client) -> dict:
    r = client.post("/邻域挂缆/布场")
    assert r.status_code == 200, r.text
    return r.json()


def 签照(client, 域号: str, 桥号: str, 持道: str = "列") -> dict:
    r = client.post("/邻域挂缆/签发域照",
                    json={"域号": 域号, "桥号": 桥号, "持道": 持道})
    assert r.status_code == 200, r.text
    return r.json()


def 桥表(client) -> dict:
    return {b["桥号"]: b for b in client.get("/桥盘台").json()}


def test_料头写死_FOREIGN_BR_本域桥预置(client):
    s = 布场(client)
    assert s["料头"] == "FOREIGN-BR"
    assert s["本域桥"] == "LOCAL-BR"
    assert s["护照前缀"] == "域照"
    assert s["日志键"] == "foreign-ns-cable"
    assert s["料袋"] == ["ns_cable_ok", "ns_cable_foreign"]
    桥 = {b["桥号"]: b for b in s["桥盘台"]}
    assert 桥["FOREIGN-BR"]["所属域"] == "域乙"
    assert 桥["LOCAL-BR"]["所属域"] == "域甲"
    常 = client.get("/邻域挂缆/常量").json()
    assert 常["料头"] == "FOREIGN-BR" and 常["本域桥"] == "LOCAL-BR"
    # 网域袋同屏在册
    域 = {d["域号"] for d in client.get("/网域袋").json()}
    assert {"域甲", "域乙"} <= 域


def test_本域挂_桥列持照_绿灯_前缀本域_护照核回_可点验(client):
    布场(client)
    照 = 签照(client, "域甲", "LOCAL-BR", "列")
    assert 照["护照号"].startswith("域照-")
    assert 照["核回"] == {"域号": "域甲", "桥号": "LOCAL-BR", "护照号": 照["护照号"]}

    r = client.post("/邻域挂缆/本域挂", json={"桥号": "LOCAL-BR"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["ok"] is True and j["灯"] == "绿"
    assert j["钮"] == "本域挂"
    assert j["域号"] == "域甲" and j["域前缀"] == "域甲"
    assert j["桥号"] == "LOCAL-BR"
    assert j["核回"] == {"域号": "域甲", "桥号": "LOCAL-BR", "护照号": 照["护照号"]}
    缆号 = j["缆号"]

    # 挂缆单：恰一条活缆，行前缀是本域号，绝不出现邻域号
    rows = client.get("/挂缆单").json()
    活 = [x for x in rows if x["态"] != "卸"]
    assert len(活) == 1
    row = 活[0]
    assert row["缆号"] == 缆号
    assert row["域号"] == "域甲"
    assert row["域前缀"] == "域甲"
    assert "域乙" not in (row["域前缀"] or "")
    assert "FOREIGN-BR" not in (row["域前缀"] or "")
    assert row["灯"] == "绿"
    # 列通道权威在桥盘台域列：缆单不双写护照号
    assert (row["护照号"] or "") == ""

    # 桥盘台域列与护照域号同屏
    桥 = 桥表(client)["LOCAL-BR"]
    assert 桥["护照号"] == 照["护照号"]
    assert 桥["所属域"] == "域甲"
    assert 桥["护照域号"] == "域甲"
    assert 桥["护照态"] == "发" and 桥["护照有效"] == 1

    # 本域挂绿灯可点验
    v = client.get(f"/邻域挂缆/点验?缆号={缆号}").json()
    assert v["灯"] == "绿" and v["核位"] == "通过"
    assert v["域号"] == "域甲" and v["桥号"] == "LOCAL-BR"
    assert v["域前缀"] == "域甲"
    assert v["核回"]["护照号"] == 照["护照号"]

    # 桥纽核回：域号 / 护照有无 / 挂缆域前缀
    k = client.get("/桥纽核").json()
    assert k["核对位"] == "通过", k["问题"]
    核 = [x for x in k["核回"] if x["缆号"] == 缆号][0]
    assert 核["域号"] == "域甲"
    assert 核["桥号"] == "LOCAL-BR"
    assert 核["挂缆域前缀"] == "域甲"
    assert 核["护照有无"] is True and 核["持道"] == "列"
    assert 核["单与列双写"] is False

    # 三处一起刷新后的计数
    p = client.get("/邻域挂缆/盘面").json()
    assert p["本域挂缆数"] == 1
    assert p["挂缆单"][0]["缆号"] == 缆号
    assert any(b["桥号"] == "LOCAL-BR" and b["护照号"] == 照["护照号"] for b in p["桥盘台"])
    assert any(d["域号"] == "域甲" for d in p["网域袋"])

    # ns_cable_ok 料袋：料头=桥，三元组齐全
    bag = client.get("/料袋/ns_cable_ok").json()["记录"]
    assert len(bag) == 1
    rec = bag[0]
    assert rec["料头"] == "LOCAL-BR" and rec["灯"] == "绿" and rec["结果"] == "成"
    assert rec["护照三元组"] == {"域号": "域甲", "桥号": "LOCAL-BR", "护照号": 照["护照号"]}


def test_本域挂_单持照绿_桥列不双写_邻域护照不抬计数(client):
    布场(client)
    单照 = 签照(client, "域甲", "LOCAL-BR", "单")
    r = client.post("/邻域挂缆/本域挂",
                    json={"桥号": "LOCAL-BR", "护照号": 单照["护照号"]})
    assert r.status_code == 200, r.text
    assert r.json()["灯"] == "绿" and r.json()["持道"] == "单"
    缆号 = r.json()["缆号"]

    row = [x for x in client.get("/挂缆单").json() if x["缆号"] == 缆号][0]
    assert row["护照号"] == 单照["护照号"]          # 挂缆单侧持照
    assert 桥表(client)["LOCAL-BR"]["护照号"] == ""  # 桥盘台域列不得双写

    # 邻域桥持邻域护照并走邻域挂（只留 foreign 料，不进本域单）
    邻照 = 签照(client, "域乙", "FOREIGN-BR", "列")
    fr = client.post("/邻域挂缆/邻域挂", json={"桥号": "FOREIGN-BR"})
    assert fr.status_code == 200, fr.text
    assert fr.json()["核回"]["护照号"] == 邻照["护照号"]
    assert fr.json()["不进本域单"] is True and fr.json()["灯"] != "绿"

    # 本域挂缆单计数不被邻域护照/邻域留料抬高
    rows = client.get("/挂缆单").json()
    assert len([x for x in rows if x["态"] != "卸"]) == 1
    assert all(x["域号"] == "域甲" and x["域前缀"] == "域甲" for x in rows)
    assert client.get("/总览").json()["挂缆数"] == 1
    assert client.get("/邻域挂缆/盘面").json()["本域挂缆数"] == 1
    assert len(client.get("/料袋/ns_cable_foreign").json()["记录"]) >= 1


def test_单与列双写即错_整拒不落缆(client):
    布场(client)
    签照(client, "域甲", "LOCAL-BR", "列")
    单照 = 签照(client, "域甲", "LOCAL-BR", "单")
    r = client.post("/邻域挂缆/本域挂",
                    json={"桥号": "LOCAL-BR", "护照号": 单照["护照号"]})
    assert r.status_code == 400
    j = r.json()
    assert j["ok"] is False and j["灯"] == "红"
    assert j["错码"] == "单列双写"
    # 双写整拒：挂缆单仍然空
    assert client.get("/挂缆单").json() == []
    assert client.get("/料袋/ns_cable_ok").json()["记录"] == []


def test_护照禁止手改_伪造号整拒(client):
    布场(client)
    # 签发接口忽略客户端塞入的护照号，永远服务端生成「域照-」号
    r = client.post("/邻域挂缆/签发域照", json={
        "域号": "域甲", "桥号": "LOCAL-BR", "持道": "列", "护照号": "域照-手改000"})
    assert r.status_code == 200, r.text
    assert r.json()["护照号"] != "域照-手改000"
    assert r.json()["护照号"].startswith("域照-")
    # 伪造/手改护照号在挂缆核回时查无此照 → 域护照空，红
    布场(client)
    r = client.post("/邻域挂缆/本域挂",
                    json={"桥号": "LOCAL-BR", "护照号": "域照-手改000"})
    assert r.status_code == 400
    assert r.json()["错码"] == "域护照空" and r.json()["灯"] == "红"
    # 没有任何修改护照的 PUT/PATCH 通道
    assert client.put("/邻域挂缆/抽域照", json={"护照号": "x"}).status_code == 405


def test_剪贴板贴口名只作端口_料头仍取跨桥选的桥(client, tmp_path):
    布场(client)
    签照(client, "域甲", "LOCAL-BR", "列")
    贴的口 = "veth-nsc-local-a"  # 模拟操作员从剪贴板贴入口名
    r = client.post("/邻域挂缆/本域挂", json={"桥号": "LOCAL-BR", "口名": 贴的口})
    assert r.status_code == 200, r.text
    rec = client.get("/料袋/ns_cable_ok").json()["记录"][0]
    assert rec["口名"] == 贴的口
    assert rec["料头"] == "LOCAL-BR"          # 料名/料头是跨桥选目标的桥
    assert rec["料头"] != 贴的口
    袋文件 = list((tmp_path / "料袋" / "ns_cable_ok").glob("*.json"))
    assert 袋文件 and all(贴的口 not in f.name for f in 袋文件)

    # 贴了不在活对端上的口名：整拒，且不新增 ok 料（先前那份好料仍在）
    好料数 = len(client.get("/料袋/ns_cable_ok").json()["记录"])
    assert 好料数 == 1
    r = client.post("/邻域挂缆/本域挂",
                    json={"桥号": "LOCAL-BR", "口名": "剪贴板脏口-999"})
    assert r.status_code == 400
    assert r.json()["错码"] == "口名不在活对端上"
    袋 = client.get("/料袋/ns_cable_ok").json()["记录"]
    assert len(袋) == 1
    assert all(x.get("口名") != "剪贴板脏口-999" for x in 袋)
