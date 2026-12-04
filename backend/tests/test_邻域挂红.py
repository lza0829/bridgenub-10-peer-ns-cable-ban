# -*- coding: utf-8 -*-
"""验收：邻域挂红（FOREIGN-BR / 域乙）。

覆盖题面：
- 选中邻域桥 FOREIGN-BR、域护照栏空时点邻域挂：整拒，HTTP 400，回包灯红，
  错码 exactly「域护照空」；不写挂缆单；
- 邻串日志键 foreign-ns-cable，可按域号过滤/下载；拒料落 ns_cable_foreign/；
- 本域挂钮对着 FOREIGN-BR 同样失败闭（目标桥域 != 本域），行前缀不得写成邻域口；
- 抽护照后再点邻域挂必须红；拿已抽照号也红；
- 邻域挂回包缺护照（核不回三元组）整拒，不留半缆；
- 即使邻域护照有效、邻域挂留料，也绝不进本域挂缆单、不抬高本域计数。
"""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import os  # noqa: E402

os.environ.setdefault("数据目录", str(Path(__file__).resolve().parent / "_testdata_邻域挂红"))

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


def test_选FOREIGN_BR无护照_邻域挂红_错码域护照空(client):
    布场(client)
    # 场景初态：FOREIGN-BR 域列无护照
    桥 = {b["桥号"]: b for b in client.get("/桥盘台").json()}["FOREIGN-BR"]
    assert 桥["所属域"] == "域乙" and not 桥["护照号"]

    r = client.post("/邻域挂缆/邻域挂", json={"桥号": "FOREIGN-BR"})
    assert r.status_code == 400
    j = r.json()
    assert j["ok"] is False
    assert j["灯"] == "红"
    assert j["错码"] == "域护照空"
    assert "域护照空" in j["消息"]

    # 整拒：本域挂缆单一条都不许有（更不许出现域乙行/邻域口前缀）
    rows = client.get("/挂缆单").json()
    assert rows == []

    # 邻串日志：键 foreign-ns-cable，按域号过滤命中
    logs = client.get("/邻串日志", params={"域号": "域乙"}).json()["行"]
    assert logs, "域乙邻串日志不能为空"
    assert all(x["键"] == "foreign-ns-cable" for x in logs)
    assert any(x["错码"] == "域护照空" and x["料头"] == "FOREIGN-BR"
               and x["事件"] == "邻域挂拒" for x in logs)
    all_logs = client.get("/邻串日志").json()["行"]
    assert any(x["键"] == "foreign-ns-cable" for x in all_logs)
    assert all(x["键"] == "foreign-ns-cable" for x in all_logs)

    # 拒料进 ns_cable_foreign，ns_cable_ok 保持空
    foreign = client.get("/料袋/ns_cable_foreign").json()["记录"]
    assert len(foreign) == 1
    rec = foreign[0]
    assert rec["料头"] == "FOREIGN-BR" and rec["域号"] == "域乙"
    assert rec["灯"] == "红" and rec["结果"] == "拒"
    assert rec["错码"] == "域护照空"
    assert client.get("/料袋/ns_cable_ok").json()["记录"] == []


def test_本域挂钮对着FOREIGN_BR_域闸红_不写本域单不写邻域前缀(client):
    布场(client)
    r = client.post("/邻域挂缆/本域挂", json={"桥号": "FOREIGN-BR"})
    assert r.status_code == 400
    j = r.json()
    assert j["灯"] == "红" and j["错码"] == "目标桥域不符本域"

    assert client.get("/挂缆单").json() == []
    logs = client.get("/邻串日志", params={"域号": "域乙"}).json()["行"]
    assert any(x["事件"] == "本域挂-目标桥为邻域" and x["错码"] == "目标桥域不符本域"
               for x in logs)
    bag = client.get("/料袋/ns_cable_foreign").json()["记录"]
    assert any(x["料头"] == "FOREIGN-BR" and x["错码"] == "目标桥域不符本域" for x in bag)
    # 本域挂缆单里永远不得出现邻域号/邻域口前缀
    p = client.get("/邻域挂缆/盘面").json()
    assert p["本域挂缆数"] == 0
    assert all("域乙" not in (x.get("域前缀") or "") for x in p["挂缆单"])


def test_抽护照后再点邻域挂必须红(client):
    布场(client)
    照 = 签照(client, "域乙", "FOREIGN-BR", "列")
    # 有有效邻域护照时：回包核回三元组，邻域留料但不进本域单
    ok = client.post("/邻域挂缆/邻域挂", json={"桥号": "FOREIGN-BR"})
    assert ok.status_code == 200, ok.text
    assert ok.json()["核回"] == {"域号": "域乙", "桥号": "FOREIGN-BR",
                                 "护照号": 照["护照号"]}
    assert client.get("/挂缆单").json() == []

    # 抽护照：桥盘台域列指针清空，护照态变抽
    w = client.post("/邻域挂缆/抽域照", json={"护照号": 照["护照号"]})
    assert w.status_code == 200 and w.json()["态"] == "抽"
    桥 = {b["桥号"]: b for b in client.get("/桥盘台").json()}["FOREIGN-BR"]
    assert 桥["护照号"] == ""

    # 抽后按界面路径再点邻域挂（不带护照号，只认桥列）→ 域护照空，红
    r = client.post("/邻域挂缆/邻域挂", json={"桥号": "FOREIGN-BR"})
    assert r.status_code == 400
    assert r.json()["灯"] == "红" and r.json()["错码"] == "域护照空"

    # 即使把已抽护照号当单侧照递回，也必须红（域护照已抽）
    r2 = client.post("/邻域挂缆/邻域挂",
                    json={"桥号": "FOREIGN-BR", "护照号": 照["护照号"]})
    assert r2.status_code == 400
    assert r2.json()["灯"] == "红" and r2.json()["错码"] == "域护照已抽"

    assert client.get("/挂缆单").json() == []
    # 抽照动作本身也落 foreign-ns-cable 日志
    logs = client.get("/邻串日志", params={"域号": "域乙"}).json()["行"]
    assert any(x["事件"] == "抽护照" for x in logs)


def test_邻域挂回包缺护照整拒_不留半缆_and_日志可下载过滤(client):
    布场(client)
    # 制造一次缺照整拒（回包/响应里没有可核回的护照三元组）
    r = client.post("/邻域挂缆/邻域挂", json={"桥号": "FOREIGN-BR", "护照号": ""})
    assert r.status_code == 400 and r.json()["错码"] == "域护照空"
    body = r.json()
    assert "核回" not in body  # 缺护照时回包不得带伪核回
    assert client.get("/挂缆单").json() == []

    # 按域号过滤下载：JSON 附件，内容只含域乙键日志
    d = client.get("/邻串日志/下载", params={"域号": "域乙"})
    assert d.status_code == 200
    assert "attachment" in d.headers["content-disposition"]
    assert "foreign-ns-cable" in d.headers["content-disposition"]
    payload = d.json()
    assert payload["键"] == "foreign-ns-cable" and payload["域号"] == "域乙"
    assert payload["行数"] >= 1
    assert all(x["域号"] == "域乙" and x["键"] == "foreign-ns-cable" for x in payload["行"])

    d_all = client.get("/邻串日志/下载")
    assert d_all.status_code == 200 and d_all.json()["行数"] >= 1


def test_邻域有效护照留料_不抬高本域挂缆单计数(client):
    布场(client)
    签照(client, "域乙", "FOREIGN-BR", "列")
    r = client.post("/邻域挂缆/邻域挂", json={"桥号": "FOREIGN-BR"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["灯"] == "留" and j["不进本域单"] is True
    # 本域挂缆单 / 总览计数 / 盘面计数全部仍为 0
    assert client.get("/挂缆单").json() == []
    assert client.get("/总览").json()["挂缆数"] == 0
    p = client.get("/邻域挂缆/盘面").json()
    assert p["本域挂缆数"] == 0
    assert p["邻域料数"] >= 1
    rec = client.get("/料袋/ns_cable_foreign").json()["记录"]
    assert any(x["结果"] == "留料不入本域单" and x["灯"] == "留" for x in rec)
    logs = client.get("/邻串日志", params={"域号": "域乙"}).json()["行"]
    assert any(x["事件"] == "邻域挂留料" for x in logs)
