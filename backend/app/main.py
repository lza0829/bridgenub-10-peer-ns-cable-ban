from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import seed
from app.modules.邻域挂缆禁串 import 域照拒
from app.routers import api

app = FastAPI(title="桥纽", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(域照拒)
async def _域照拒_handler(_: Request, exc: 域照拒):
    # 失败闭：统一回 400 + 顶层 错码/灯=红，测试与前端都能直接核
    return JSONResponse(
        status_code=400,
        content={
            "ok": False,
            "灯": "红",
            "错码": exc.错码,
            "消息": exc.消息,
            **(exc.附加 or {}),
        },
    )


@app.on_event("startup")
def _启动():
    seed.初始化库()


app.include_router(api)
