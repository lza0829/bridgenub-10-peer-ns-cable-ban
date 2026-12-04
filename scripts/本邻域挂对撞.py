#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本邻域挂对撞 —— 本域挂钮 vs 邻域挂钮同窗并发对撞验收脚本。

纯标准库实现（不依赖 fastapi/pytest）：直接驱动
``app.modules.邻域挂缆禁串`` 的服务入口，每个线程用独立 sqlite 连接，
与 HTTP 路由走的是同一套守卫/料袋/日志代码。

三轮对撞：
  1. 同窗两钮：本域挂（LOCAL-BR + 域照列照）应绿；邻域挂（FOREIGN-BR 无照）
     必须红、错码「域护照空」；败方不得绿；本域挂缆单只一条域甲行。
  2. 同口双挂：两钮/两请求并发挂同一本域口，恰一胜绿，败方红（口已挂缆），
     活口唯一索引兜底，不得出现重复缆。
  3. 双域持照：本域挂绿、邻域挂持有效域乙照只「留料」不进本域单，
     邻域护照不得抬高本域挂缆单计数。

另核：料袋 ``ns_cable_ok/`` 与 ``ns_cable_foreign/`` 落料、邻串日志键
``foreign-ns-cable`` 可按域号过滤。

用法：
  python3 scripts/本邻域挂对撞.py                 # 料袋落仓库根 ./ns_cable_*
  python3 scripts/本邻域挂对撞.py --料袋根 /tmp/x --数据目录 /tmp/db
退出码 0 = 全部不变量成立；1 = 有对撞败方假绿/串单。
"""
from __future__ import annotations

import argparse
import os
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path

脚本路径 = Path(__file__).resolve()
仓库根 = 脚本路径.parent.parent
后端目录 = 仓库根 / "backend"


def 解析参数():
    p = argparse.ArgumentParser(description="本邻域挂对撞")
    p.add_argument("--料袋根", default=str(仓库根),
                   help="料袋根目录；其下应有 ns_cable_ok/ 与 ns_cable_foreign/（默认仓库根）")
    p.add_argument("--数据目录", default="",
                   help="SQLite 数据目录（默认临时目录）")
    return p.parse_args()


参数 = 解析参数()
数据目录 = 参数.数据目录 or tempfile.mkdtemp(prefix="bn-ns-collision-db-")
料袋根 = Path(参数.料袋根)
# 必须在 import app.db 之前设置：db.库路径 在导入时按 数据目录 计算
os.environ["数据目录"] = 数据目录
os.environ["料袋目录"] = str(料袋根)
sys.path.insert(0, str(后端目录))

from app.db import 连接  # noqa: E402
from app.modules import 邻域挂缆禁串 as 邻串  # noqa: E402

通过 = 0
失败 = []


def 检查(条件: bool, 说明: str):
    global 通过
    if 条件:
        通过 += 1
        print(f"  [过] {说明}")
    else:
        失败.append(说明)
        print(f"  [败] {说明}")


def 打( fn):
    """在当前线程内开独立连接跑一次挂缆，归一化成败/灯/错码。"""
    conn = 连接()
    try:
        try:
            r = fn(conn)
            return {"ok": True, "灯": r.get("灯"), "结果": r, "错码": "", "附加": {}}
        except 邻串.域照拒 as e:
            return {"ok": False, "灯": "红", "错码": e.错码, "消息": e.消息, "附加": e.附加}
        except sqlite3.IntegrityError as e:  # 活口唯一索引兜底
            return {"ok": False, "灯": "红", "错码": 邻串.错码_口挂, "消息": str(e), "附加": {}}
        except Exception as e:  # 对撞中任何意外都按失败闭处理，绝不许冒绿
            return {"ok": False, "灯": "红", "错码": "内部异常", "消息": repr(e), "附加": {}}
    finally:
        conn.close()


def 并发两跑(fn_a, fn_b):
    闸 = threading.Barrier(2)
    箱 = {}

    def 跑(名, fn):
        闸.wait()
        箱[名] = 打(fn)

    t1 = threading.Thread(target=跑, args=("甲", fn_a))
    t2 = threading.Thread(target=跑, args=("乙", fn_b))
    t1.start(); t2.start(); t1.join(); t2.join()
    return 箱["甲"], 箱["乙"]


def 验库():
    c = 连接()
    try:
        活缆 = [dict(r) for r in c.execute(
            "SELECT * FROM 挂缆单 WHERE 态!='卸' ORDER BY 缆号").fetchall()]
        本域数 = 邻串.本域缆数(c)
        域乙日志 = 邻串.读日志(c, 邻串.邻域号)
        全部日志 = 邻串.读日志(c)
        return 活缆, 本域数, 域乙日志, 全部日志
    finally:
        c.close()


def 主():
    print("=" * 72)
    print("本邻域挂对撞  仓库根=%s" % 仓库根)
    print("数据目录=%s  料袋根=%s" % (数据目录, 料袋根))
    print("写死料头 FOREIGN-BR / 本域桥 LOCAL-BR / 护照前缀 域照 / 日志键 foreign-ns-cable")
    print("=" * 72)

    c = 连接()
    try:
        场景 = 邻串.布场(c)
        检查(场景["料头"] == "FOREIGN-BR", "布场料头写死 FOREIGN-BR")
        检查(场景["本域桥"] == "LOCAL-BR", "本域可挂桥预置 LOCAL-BR")

        # ---------- 第一轮：同窗两钮，本域持照绿 vs 邻域无照红 ----------
        print("\n[第一轮] 同窗两钮对撞：本域挂(LOCAL-BR+列照) ‖ 邻域挂(FOREIGN-BR 无照)")
        本照 = 邻串.签发域照(c, 邻串.本域号, 邻串.本域桥号, "列")
        a1, b1 = 并发两跑(
            lambda conn: 邻串.本域挂(conn, 邻串.本域桥号, "", ""),
            lambda conn: 邻串.邻域挂(conn, 邻串.邻域料头, "", ""),
        )
        print("  本域挂回包:", {k: a1.get(k) for k in ("ok", "灯", "错码")},
              a1.get("结果", {}).get("缆号", ""))
        print("  邻域挂回包:", {k: b1.get(k) for k in ("ok", "灯", "错码")}, b1.get("消息", ""))
        检查(a1["ok"] and a1["灯"] == "绿", "第一轮 本域挂胜方亮绿")
        检查(a1.get("结果", {}).get("域前缀") == "域甲", "第一轮 本域行前缀=域甲")
        检查(a1.get("结果", {}).get("核回", {}).get("护照号") == 本照["护照号"],
              "第一轮 本域绿灯核回域护照三元组")
        检查((not b1["ok"]) and b1["灯"] == "红" and b1["错码"] == 邻串.错码_空照,
              "第一轮 邻域挂败方红且错码=域护照空")
        检查(b1["灯"] != "绿", "第一轮 败方不得绿")

        活缆, 本域数, 域乙日志, 全部日志 = 验库()
        检查(len(活缆) == 1 and 活缆[0]["域号"] == "域甲"
              and 活缆[0]["域前缀"] == "域甲" and 活缆[0]["灯"] == "绿",
              "第一轮 挂缆单恰一条域甲绿缆，无邻域串单")
        检查(all(r["域号"] != "域乙" and "域乙" not in (r["域前缀"] or "") for r in 活缆),
              "第一轮 本域挂缆单域前缀不出现邻域号")
        检查(本域数 == 1, "第一轮 本域挂缆单计数=1")
        检查(any(x["键"] == "foreign-ns-cable" and x["错码"] == "域护照空" for x in 域乙日志),
              "第一轮 域乙日志含 foreign-ns-cable/域护照空")
        检查(all(x["键"] == "foreign-ns-cable" for x in 全部日志),
              "第一轮 邻串日志键统一为 foreign-ns-cable")
        ok袋 = 料袋根 / 邻串.料袋_OK
        外袋 = 料袋根 / 邻串.料袋_FOREIGN
        检查(ok袋.is_dir() and 外袋.is_dir(), "料袋目录 ns_cable_ok/ 与 ns_cable_foreign/ 就位")
        检查((ok袋 / Path(a1["结果"]["料"]["文件"])).exists(), "第一轮 本域成缆料落 ns_cable_ok/")
        检查((外袋 / Path(b1["附加"]["料"]["文件"])).exists(), "第一轮 邻域拒料落 ns_cable_foreign/")

        # ---------- 第二轮：同口双挂并发，活口唯一 ----------
        print("\n[第二轮] 同口双挂对撞：两请求并发挂同一本域口 veth-nsc-local-a")
        邻串.布场(c)
        邻串.签发域照(c, 邻串.本域号, 邻串.本域桥号, "列")
        口 = "veth-nsc-local-a"
        a2, b2 = 并发两跑(
            lambda conn: 邻串.本域挂(conn, 邻串.本域桥号, 口, ""),
            lambda conn: 邻串.本域挂(conn, 邻串.本域桥号, 口, ""),
        )
        print("  双挂回包 A:", {k: a2.get(k) for k in ("ok", "灯", "错码")})
        print("  双挂回包 B:", {k: b2.get(k) for k in ("ok", "灯", "错码")})
        绿数 = sum(1 for o in (a2, b2) if o["ok"] and o["灯"] == "绿")
        检查(绿数 == 1, "第二轮 同口对撞恰一胜绿")
        败 = [o for o in (a2, b2) if not (o["ok"] and o["灯"] == "绿")][0]
        检查(败["灯"] == "红" and 败["错码"] == 邻串.错码_口挂,
              "第二轮 败方失败闭红（口已挂缆/唯一索引），不得绿")
        活缆2, 本域数2, _, _ = 验库()
        检查(len(活缆2) == 1 and 活缆2[0]["口名"] == 口,
              "第二轮 活口唯一：该口仅一条活缆")
        检查(本域数2 == 1, "第二轮 本域计数=1")

        # ---------- 第三轮：双域持照对撞，邻域只留料不抬计数 ----------
        print("\n[第三轮] 双域持照对撞：本域挂(域甲照) ‖ 邻域挂(域乙照)")
        邻串.布场(c)
        邻串.签发域照(c, 邻串.本域号, 邻串.本域桥号, "列")
        邻串.签发域照(c, 邻串.邻域号, 邻串.邻域料头, "列")
        a3, b3 = 并发两跑(
            lambda conn: 邻串.本域挂(conn, 邻串.本域桥号, "", ""),
            lambda conn: 邻串.邻域挂(conn, 邻串.邻域料头, "", ""),
        )
        print("  本域挂回包:", {k: a3.get(k) for k in ("ok", "灯", "错码")})
        print("  邻域挂回包:", {k: b3.get(k) for k in ("ok", "灯", "错码")},
              "不进本域单=", b3.get("结果", {}).get("不进本域单"))
        检查(a3["ok"] and a3["灯"] == "绿", "第三轮 本域挂绿")
        检查(b3["ok"] and b3["灯"] != "绿" and b3["结果"].get("不进本域单") is True,
              "第三轮 邻域持照只留料（灯=留），不冒绿、不进本域单")
        活缆3, 本域数3, 域乙日志3, _ = 验库()
        检查(len(活缆3) == 1 and 活缆3[0]["域号"] == "域甲",
              "第三轮 挂缆单仅本域一条；邻域护照未写单")
        检查(本域数3 == 1, "第三轮 邻域护照未抬高本域挂缆单计数（=1）")
        检查(any(x["事件"] == "邻域挂留料" for x in 域乙日志3),
              "第三轮 邻域留料记 foreign-ns-cable 日志")
        检查((外袋 / Path(b3["结果"]["料"]["文件"])).exists(), "第三轮 邻域留料落 ns_cable_foreign/")

    finally:
        c.close()

    print("\n" + "=" * 72)
    print("对撞检查通过 %d 项；失败 %d 项" % (通过, len(失败)))
    if 失败:
        print("对撞结论：不成立 —— 败方假绿或本邻串单：")
        for x in 失败:
            print("  - " + x)
        print("=" * 72)
        return 1
    print("对撞结论：本邻挂对撞全部不变量成立（胜方绿可点验，败方红失败闭，无串单）")
    print("料袋：%s/{ns_cable_ok,ns_cable_foreign}" % 料袋根)
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
