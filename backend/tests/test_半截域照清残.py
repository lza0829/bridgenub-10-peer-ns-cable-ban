# -*- coding: utf-8 -*-
"""验收：半截域护照清残。

覆盖题面：
- 护照写到一半（域护照行态=半/程段=半，袋内留 .tmp.json 残件，甚至桥盘台域列
  已挂残照指针）时，拉起盘面不得把残照当有效，本域挂严禁假绿；
- 半截残照被核护照识别为「域护照半截」并失败闭；
- 清残动作单独返回绿（即使没有残可清也 ok/灯绿），清掉残照、列指针与残件；
- 清残后重新签发完整域照，本域挂恢复绿灯且点验通过。
"""
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("数据目录", str(Path(__file__).resolve().parent / "_testdata_半截域照清残"))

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


def test_半截护照未发_拉起禁假本域挂绿_入列也不认(client, tmp_path):
    布场(client)
    h = client.post("/邻域挂缆/造半截照",
                    json={"域号": "域甲", "桥号": "LOCAL-BR", "入列": True}).json()
    assert h["态"] == "半" and h["程段"] == "半"
    assert h["护照号"].startswith("域照-")

    # 拉起（盘面刷新）：残照可见但有效位为 0，本域计数为 0
    p = client.get("/邻域挂缆/盘面").json()
    半 = [x for x in p["域护照"] if x["护照号"] == h["护照号"]]
    assert len(半) == 1 and 半[0]["态"] == "半" and 半[0]["程段"] == "半"
    桥 = [b for b in p["桥盘台"] if b["桥号"] == "LOCAL-BR"][0]
    assert 桥["护照号"] == h["护照号"]
    assert 桥["护照有效"] == 0
    assert p["本域挂缆数"] == 0

    # 桥列指针指向半截照 → 本域挂必须红（域护照半截），不得假绿
    r = client.post("/邻域挂缆/本域挂", json={"桥号": "LOCAL-BR"})
    assert r.status_code == 400
    assert r.json()["灯"] == "红"
    assert r.json()["错码"] == "域护照半截"
    assert client.get("/挂缆单").json() == []
    # ok 料袋里只有半截残件（不被列为正式料），没有任何本域挂绿成料
    ok袋 = client.get("/料袋/ns_cable_ok").json()["记录"]
    assert ok袋 == []
    assert not any(x.get("灯") == "绿" for x in ok袋)

    # 残件确实落在 ok 料袋目录
    残件 = list((tmp_path / "料袋" / "ns_cable_ok").glob("*半截*"))
    assert 残件 and 残件[0].suffix == ".json"


def test_半截照未入列_同样不得作准(client):
    布场(client)
    h = client.post("/邻域挂缆/造半截照",
                    json={"域号": "域甲", "桥号": "LOCAL-BR", "入列": False}).json()
    p = client.get("/邻域挂缆/盘面").json()
    桥 = [b for b in p["桥盘台"] if b["桥号"] == "LOCAL-BR"][0]
    assert 桥["护照号"] == ""  # 写到一半未动桥列
    # 桥列无照、请求也不带号 → 域护照空；带上半截号 → 域护照半截
    r = client.post("/邻域挂缆/本域挂", json={"桥号": "LOCAL-BR"})
    assert r.status_code == 400 and r.json()["错码"] == "域护照空"
    r2 = client.post("/邻域挂缆/本域挂",
                     json={"桥号": "LOCAL-BR", "护照号": h["护照号"]})
    assert r2.status_code == 400 and r2.json()["错码"] == "域护照半截"
    assert client.get("/挂缆单").json() == []


def test_清残单独绿_清照清指针清残件(client, tmp_path):
    布场(client)
    # 没有任何残时，清残动作本身仍单独返回绿
    r = client.post("/邻域挂缆/清残")
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is True and j["灯"] == "绿"
    assert j["清残照"] == 0 and j["清残件"] == 0

    # 造两份残（一份入列、一份不入列），并在两个料袋各留残件名
    h1 = client.post("/邻域挂缆/造半截照",
                     json={"域号": "域甲", "桥号": "LOCAL-BR", "入列": True}).json()
    h2 = client.post("/邻域挂缆/造半截照",
                     json={"域号": "域乙", "桥号": "FOREIGN-BR", "入列": False}).json()
    (tmp_path / "料袋" / "ns_cable_foreign" / "半截邻域照.tmp.json").write_text("{}", encoding="utf-8")

    r = client.post("/邻域挂缆/清残")
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is True and j["灯"] == "绿"
    assert j["清残照"] == 2
    assert j["清残件"] >= 2  # h1 的 .tmp.json + 手工 foreign 残件

    p = client.get("/邻域挂缆/盘面").json()
    assert all(x["态"] != "半" and x["程段"] != "半" for x in p["域护照"])
    assert all(x["护照号"] not in (h1["护照号"], h2["护照号"]) for x in p["域护照"])
    for 号 in ("LOCAL-BR", "FOREIGN-BR"):
        b = [x for x in p["桥盘台"] if x["桥号"] == 号][0]
        assert b["护照号"] == ""
    assert not list((tmp_path / "料袋" / "ns_cable_ok").glob("*半截*"))
    assert not list((tmp_path / "料袋" / "ns_cable_foreign").glob("*半截*"))


def test_清残后正经域照_本域挂恢复绿并可点验(client):
    布场(client)
    client.post("/邻域挂缆/造半截照",
                json={"域号": "域甲", "桥号": "LOCAL-BR", "入列": True})
    assert client.post("/邻域挂缆/清残").json()["灯"] == "绿"

    照 = client.post("/邻域挂缆/签发域照",
                     json={"域号": "域甲", "桥号": "LOCAL-BR", "持道": "列"}).json()
    r = client.post("/邻域挂缆/本域挂", json={"桥号": "LOCAL-BR"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["灯"] == "绿" and j["域前缀"] == "域甲"
    assert j["核回"]["护照号"] == 照["护照号"]

    v = client.get(f"/邻域挂缆/点验?缆号={j['缆号']}").json()
    assert v["灯"] == "绿" and v["核位"] == "通过"
    k = client.get("/桥纽核").json()
    assert k["核对位"] == "通过", k["问题"]
