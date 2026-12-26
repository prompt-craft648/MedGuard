@echo off
chcp 65001 >nul
setlocal
title 家庭智能药箱 - 一键启动器

set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"

echo ========================================================
echo   家庭药箱"防过期与成分冲突"智能管理系统 - 一键启动器
echo ========================================================
echo.

if not exist "%BACKEND%\.venv\Scripts\python.exe" (
    echo [1/4] 首次运行：正在创建 Python 虚拟环境并安装后端依赖...
    pushd "%BACKEND%"
    python -m venv .venv
    if errorlevel 1 (
        echo [错误] 未检测到 Python，请先安装 Python 3.10+ 并勾选 Add to PATH。
        popd
        pause
        exit /b 1
    )
    ".venv\Scripts\pip.exe" install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 后端依赖安装失败，请检查网络连接。
        popd
        pause
        exit /b 1
    )
    popd
) else (
    echo [1/4] 后端 Python 虚拟环境已就绪。
)

if not exist "%FRONTEND%\node_modules" (
    echo [2/4] 首次运行：正在安装前端依赖...
    pushd "%FRONTEND%"
    call npm.cmd install
    if errorlevel 1 (
        echo [错误] 前端依赖安装失败，请确认已安装 Node.js 18+ 并检查网络。
        popd
        pause
        exit /b 1
    )
    popd
) else (
    echo [2/4] 前端 node_modules 依赖已就绪。
)

echo [3/4] 正在启动后端服务（端口 8000）...
start "MedGuard-Backend" cmd /k "chcp 65001 >nul && cd /d ""%BACKEND%"" && "".venv\Scripts\python.exe"" -m uvicorn app.main:app --reload --port 8000"

echo [4/4] 正在启动前端服务（端口 5173，已启用 HTTPS 与局域网访问）...
start "MedGuard-Frontend" cmd /k "chcp 65001 >nul && cd /d ""%FRONTEND%"" && npm.cmd run dev"

echo.
echo --------------------------------------------------------
echo  本机主界面（推荐）: https://localhost:5173
echo  后端接口文档      : http://127.0.0.1:8000/docs
echo.
echo  手机同一 Wi-Fi / 热点扫码访问地址（忽略本地证书提示）:
powershell -NoProfile -Command "Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' -and $_.InterfaceAlias -notlike '*VMware*' -and $_.InterfaceAlias -notlike '*Meta*' } | ForEach-Object { Write-Host ('   -> https://' + $_.IPAddress + ':5173  (' + $_.InterfaceAlias + ')') }"
echo.
echo  提示：如需停止全部服务，双击运行同目录下的「停止系统.bat」。
echo --------------------------------------------------------

timeout /t 3 /nobreak >nul
start "" "https://localhost:5173"
pause
