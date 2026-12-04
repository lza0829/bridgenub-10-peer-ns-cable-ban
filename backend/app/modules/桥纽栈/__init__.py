"""虚接口 / 桥接挂口主链。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone


class 桥纽异常(Exception):
    pass


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 新号(前缀: str) -> str:
    return f"{前缀}-{uuid.uuid4().hex[:10]}"


def 初始化(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 网域袋 (
  域号 TEXT PRIMARY KEY,
  名 TEXT NOT NULL,
  态 TEXT NOT NULL DEFAULT '活',
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 对端口 (
  对号 TEXT PRIMARY KEY,
  甲端 TEXT NOT NULL,
  乙端 TEXT NOT NULL,
  甲域 TEXT NOT NULL,
  乙域 TEXT NOT NULL,
  态 TEXT NOT NULL DEFAULT '活',
  成对时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 桥盘台 (
  桥号 TEXT PRIMARY KEY,
  名 TEXT NOT NULL,
  所属域 TEXT NOT NULL,
  态 TEXT NOT NULL DEFAULT '开',
  建时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 挂缆单 (
  缆号 TEXT PRIMARY KEY,
  口名 TEXT NOT NULL,
  桥号 TEXT NOT NULL,
  域号 TEXT NOT NULL,
  态 TEXT NOT NULL DEFAULT '挂',
  挂时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 通断试 (
  试号 TEXT PRIMARY KEY,
  源口 TEXT NOT NULL,
  目标口 TEXT NOT NULL,
  结果 TEXT NOT NULL,
  记时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 拆缆账 (
  账号 TEXT PRIMARY KEY,
  缆号 TEXT NOT NULL,
  仍忙因 TEXT NOT NULL DEFAULT '',
  错码 TEXT NOT NULL,
  记时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 空桩 (
  名 TEXT PRIMARY KEY,
  说明 TEXT NOT NULL DEFAULT '',
  态 TEXT NOT NULL DEFAULT '空'
);
CREATE TABLE IF NOT EXISTS 域护照 (
  护照号 TEXT PRIMARY KEY,
  域号 TEXT NOT NULL,
  桥号 TEXT NOT NULL,
  持道 TEXT NOT NULL DEFAULT '列',
  缆号 TEXT NOT NULL DEFAULT '',
  态 TEXT NOT NULL DEFAULT '发',
  程段 TEXT NOT NULL DEFAULT '全',
  料头 TEXT NOT NULL DEFAULT '',
  发时 TEXT NOT NULL,
  抽时 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 邻串日志 (
  日志号 TEXT PRIMARY KEY,
  键 TEXT NOT NULL,
  域号 TEXT NOT NULL DEFAULT '',
  桥号 TEXT NOT NULL DEFAULT '',
  料头 TEXT NOT NULL DEFAULT '',
  事件 TEXT NOT NULL,
  错码 TEXT NOT NULL DEFAULT '',
  详情 TEXT NOT NULL DEFAULT '',
  记时 TEXT NOT NULL
);
"""
    )
    # 旧库补列（幂等）：挂缆单侧持照 / 域前缀行前缀 / 料头 / 灯；桥盘台域列持照
    for 表, 列, 定义 in (
        ("桥盘台", "护照号", "TEXT NOT NULL DEFAULT ''"),
        ("挂缆单", "护照号", "TEXT NOT NULL DEFAULT ''"),
        ("挂缆单", "域前缀", "TEXT NOT NULL DEFAULT ''"),
        ("挂缆单", "料头", "TEXT NOT NULL DEFAULT ''"),
        ("挂缆单", "灯", "TEXT NOT NULL DEFAULT ''"),
    ):
        已有 = {r["name"] for r in c.execute(f"PRAGMA table_info({表})").fetchall()}
        if 列 not in 已有:
            c.execute(f"ALTER TABLE {表} ADD COLUMN {列} {定义}")
    # 活口唯一：同一口名至多一条未卸缆，对撞并发败方落 IntegrityError
    c.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_挂缆单_活口 "
        "ON 挂缆单(口名) WHERE 态!='卸'"
    )
    c.commit()


def 演示清台(c) -> dict:
    初始化(c)
    for t in ("拆缆账", "通断试", "挂缆单", "桥盘台", "对端口", "网域袋"):
        c.execute(f"DELETE FROM {t}")
    ts = 现在()
    c.execute(
        "INSERT INTO 网域袋(域号,名,态,入册时) VALUES(?,?,?,?)",
        ("域甲", "业务域甲", "活", ts),
    )
    c.execute(
        "INSERT INTO 网域袋(域号,名,态,入册时) VALUES(?,?,?,?)",
        ("域乙", "旁路域乙", "活", ts),
    )
    c.commit()
    return 总览(c)


def 总览(c) -> dict:
    return {
        "域数": c.execute("SELECT COUNT(*) FROM 网域袋").fetchone()[0],
        "对数": c.execute("SELECT COUNT(*) FROM 对端口").fetchone()[0],
        "活对": c.execute("SELECT COUNT(*) FROM 对端口 WHERE 态='活'").fetchone()[0],
        "桥数": c.execute("SELECT COUNT(*) FROM 桥盘台").fetchone()[0],
        "挂缆数": c.execute("SELECT COUNT(*) FROM 挂缆单 WHERE 态!='卸'").fetchone()[0],
        "忙缆": c.execute("SELECT COUNT(*) FROM 挂缆单 WHERE 态='忙'").fetchone()[0],
        "试次": c.execute("SELECT COUNT(*) FROM 通断试").fetchone()[0],
        "拆账行": c.execute("SELECT COUNT(*) FROM 拆缆账").fetchone()[0],
    }


def 演示成对(c) -> dict:
    甲 = c.execute("SELECT * FROM 网域袋 WHERE 域号='域甲'").fetchone()
    乙 = c.execute("SELECT * FROM 网域袋 WHERE 域号='域乙'").fetchone()
    if not 甲 or not 乙:
        raise 桥纽异常("请先演示清台")
    if 甲["态"] != "活" or 乙["态"] != "活":
        raise 桥纽异常("网域非活不可成对")
    ts = 现在()
    对号 = 新号("对")
    甲端 = f"veth-{对号[-6:]}-a"
    乙端 = f"veth-{对号[-6:]}-b"
    c.execute(
        "INSERT INTO 对端口(对号,甲端,乙端,甲域,乙域,态,成对时) VALUES(?,?,?,?,?,?,?)",
        (对号, 甲端, 乙端, "域甲", "域乙", "活", ts),
    )
    c.commit()
    return {"对号": 对号, "甲端": 甲端, "乙端": 乙端, "总览": 总览(c)}


def 演示建桥(c, 域号: str = "域甲") -> dict:
    域 = c.execute("SELECT * FROM 网域袋 WHERE 域号=?", (域号,)).fetchone()
    if not 域:
        raise 桥纽异常("网域不存在")
    if 域["态"] != "活":
        raise 桥纽异常("冻域不可建桥")
    ts = 现在()
    桥号 = 新号("桥")
    c.execute(
        "INSERT INTO 桥盘台(桥号,名,所属域,态,建时) VALUES(?,?,?,?,?)",
        (桥号, f"桥-{域号}", 域号, "开", ts),
    )
    c.commit()
    return {"桥号": 桥号, "总览": 总览(c)}


def 挂缆入桥(c, 桥号: str = "", 口名: str = "") -> dict:
    if not 桥号:
        桥 = c.execute("SELECT * FROM 桥盘台 WHERE 态='开' ORDER BY 建时 DESC LIMIT 1").fetchone()
    else:
        桥 = c.execute("SELECT * FROM 桥盘台 WHERE 桥号=?", (桥号,)).fetchone()
    if not 桥:
        raise 桥纽异常("无可用桥盘")
    if 桥["态"] != "开":
        raise 桥纽异常("封印桥不可挂缆")
    if not 口名:
        对 = c.execute(
            "SELECT * FROM 对端口 WHERE 甲域=? AND 态='活' ORDER BY 成对时 DESC LIMIT 1",
            (桥["所属域"],),
        ).fetchone()
        if not 对:
            raise 桥纽异常("无对端可挂")
        口名 = 对["甲端"]
        域号 = 对["甲域"]
    else:
        对 = c.execute(
            "SELECT * FROM 对端口 WHERE (甲端=? OR 乙端=?) AND 态='活'",
            (口名, 口名),
        ).fetchone()
        if not 对:
            raise 桥纽异常("口名不在活对端上")
        域号 = 对["甲域"] if 对["甲端"] == 口名 else 对["乙域"]
        if 域号 != 桥["所属域"]:
            raise 桥纽异常("跨域串挂禁")
    已 = c.execute(
        "SELECT * FROM 挂缆单 WHERE 口名=? AND 态!='卸'",
        (口名,),
    ).fetchone()
    if 已:
        raise 桥纽异常("口已挂缆")
    ts = 现在()
    缆号 = 新号("缆")
    c.execute(
        "INSERT INTO 挂缆单(缆号,口名,桥号,域号,态,挂时) VALUES(?,?,?,?,?,?)",
        (缆号, 口名, 桥["桥号"], 域号, "挂", ts),
    )
    c.commit()
    return {"缆号": 缆号, "口名": 口名, "桥号": 桥["桥号"], "总览": 总览(c)}


def 占忙点(c, 缆号: str = "") -> dict:
    if not 缆号:
        缆 = c.execute(
            "SELECT * FROM 挂缆单 WHERE 态='挂' ORDER BY 挂时 DESC LIMIT 1"
        ).fetchone()
    else:
        缆 = c.execute("SELECT * FROM 挂缆单 WHERE 缆号=?", (缆号,)).fetchone()
    if not 缆:
        raise 桥纽异常("无挂态缆")
    if 缆["态"] == "卸":
        raise 桥纽异常("已卸不可占忙")
    c.execute("UPDATE 挂缆单 SET 态='忙' WHERE 缆号=?", (缆["缆号"],))
    c.commit()
    return {"缆号": 缆["缆号"], "态": "忙", "总览": 总览(c)}


def 强拆挂缆(c, 缆号: str) -> dict:
    缆 = c.execute("SELECT * FROM 挂缆单 WHERE 缆号=?", (缆号,)).fetchone()
    if not 缆:
        raise 桥纽异常("缆不存在")
    if 缆["态"] == "卸":
        raise 桥纽异常("已卸")
    if 缆["态"] == "忙":
        账号 = 新号("拆")
        c.execute(
            "INSERT INTO 拆缆账(账号,缆号,仍忙因,错码,记时) VALUES(?,?,?,?,?)",
            (账号, 缆号, "口仍忙点", "忙点拆缆拒", 现在()),
        )
        c.commit()
        return {"ok": False, "账号": 账号, "错码": "忙点拆缆拒", "总览": 总览(c)}
    c.execute("UPDATE 挂缆单 SET 态='卸' WHERE 缆号=?", (缆号,))
    c.commit()
    return {"ok": True, "缆号": 缆号, "总览": 总览(c)}


def 通断一试(c, 源口: str = "", 目标口: str = "") -> dict:
    if not 源口 or not 目标口:
        对 = c.execute(
            "SELECT * FROM 对端口 WHERE 态='活' ORDER BY 成对时 DESC LIMIT 1"
        ).fetchone()
        if not 对:
            raise 桥纽异常("无活对端")
        源口, 目标口 = 对["甲端"], 对["乙端"]
    源挂 = c.execute(
        "SELECT * FROM 挂缆单 WHERE 口名=? AND 态!='卸'", (源口,)
    ).fetchone()
    结果 = "通" if 源挂 else "断"
    试号 = 新号("试")
    c.execute(
        "INSERT INTO 通断试(试号,源口,目标口,结果,记时) VALUES(?,?,?,?,?)",
        (试号, 源口, 目标口, 结果, 现在()),
    )
    c.commit()
    return {"试号": 试号, "结果": 结果, "总览": 总览(c)}


def 桥纽核(c) -> dict:
    问题 = []
    核回 = []
    桥核回 = []
    有护照表 = c.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='域护照'"
    ).fetchone() is not None

    def 列名(行, 名, 默认=""):
        return 行[名] if 名 in 行.keys() else 默认

    for 对 in c.execute("SELECT * FROM 对端口 WHERE 态='活'").fetchall():
        for 域 in (对["甲域"], 对["乙域"]):
            if not c.execute("SELECT 1 FROM 网域袋 WHERE 域号=?", (域,)).fetchone():
                问题.append(f"对{对['对号']}缺域{域}")
    for 桥 in c.execute("SELECT * FROM 桥盘台").fetchall():
        桥照号 = (列名(桥, "护照号") or "").strip()
        桥照域 = ""
        桥照态 = ""
        if 桥照号 and 有护照表:
            照 = c.execute("SELECT * FROM 域护照 WHERE 护照号=?", (桥照号,)).fetchone()
            if 照:
                桥照域, 桥照态 = 照["域号"], 照["态"]
                if 照["态"] == "发" and 照["程段"] == "全" and 照["域号"] != 桥["所属域"]:
                    问题.append(f"桥{桥['桥号']}域列护照域{照['域号']}与桥属域{桥['所属域']}不一致")
        桥核回.append({
            "桥号": 桥["桥号"], "域号": 桥["所属域"],
            "护照有无": bool(桥照号), "护照号": 桥照号,
            "护照域号": 桥照域, "护照态": 桥照态,
        })
    for 缆 in c.execute("SELECT * FROM 挂缆单 WHERE 态!='卸'").fetchall():
        桥 = c.execute("SELECT * FROM 桥盘台 WHERE 桥号=?", (缆["桥号"],)).fetchone()
        if not 桥:
            问题.append(f"缆{缆['缆号']}缺桥")
        elif 桥["所属域"] != 缆["域号"]:
            问题.append(f"缆{缆['缆号']}域桥不一致")
        对 = c.execute(
            "SELECT 1 FROM 对端口 WHERE (甲端=? OR 乙端=?) AND 态='活'",
            (缆["口名"], 缆["口名"]),
        ).fetchone()
        if not 对:
            问题.append(f"缆{缆['缆号']}口不在活对")
        缆照号 = (列名(缆, "护照号") or "").strip()
        桥照号 = (列名(桥, "护照号") or "").strip() if 桥 else ""
        前缀 = 列名(缆, "域前缀") or 缆["域号"]
        灯 = 列名(缆, "灯")
        料头 = 列名(缆, "料头")
        双写 = bool(缆照号 and 桥照号)
        核回.append({
            "缆号": 缆["缆号"], "域号": 缆["域号"], "桥号": 缆["桥号"],
            "挂缆域前缀": 前缀, "口名": 缆["口名"],
            "护照有无": bool(缆照号 or 桥照号),
            "护照号": 缆照号 or 桥照号,
            "持道": "单" if 缆照号 else ("列" if 桥照号 else ""),
            "单与列双写": 双写, "灯": 灯,
        })
        # 新邻域挂缆链（绿灯/带料头）才适用域护照与前缀硬核；旧主链行保持原核对口径
        if 灯 == "绿" or 料头:
            if 双写:
                问题.append(f"缆{缆['缆号']}挂缆单侧与桥盘台域列双写域护照")
            if not (缆照号 or 桥照号):
                问题.append(f"缆{缆['缆号']}本域挂绿灯却域护照空")
            elif 有护照表:
                照号 = 缆照号 or 桥照号
                照 = c.execute("SELECT * FROM 域护照 WHERE 护照号=?", (照号,)).fetchone()
                if not 照 or 照["态"] != "发" or 照["程段"] != "全":
                    问题.append(f"缆{缆['缆号']}域护照不可核回")
                elif 照["域号"] != 缆["域号"] or 照["桥号"] != 缆["桥号"]:
                    问题.append(f"缆{缆['缆号']}域护照三元组核不回")
            if 前缀 != 缆["域号"]:
                问题.append(f"缆{缆['缆号']}挂缆域前缀{前缀}与域号{缆['域号']}不一致")
            if 缆["域号"] != 前缀:
                问题.append(f"缆{缆['缆号']}行前缀写成邻域号")
    return {
        "核对位": "通过" if not 问题 else "漂移",
        "问题": 问题,
        "核回": 核回,
        "桥核回": 桥核回,
        "总览": 总览(c),
    }
