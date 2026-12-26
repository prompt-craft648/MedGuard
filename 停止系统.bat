@echo off
chcp 65001 >nul
setlocal
title 家庭智能药箱 - 停止服务

echo 正在停止 MedGuard 后端（8000）与前端（5173）服务...
powershell -NoProfile -Command "foreach ($port in 8000, 5173) { $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue; if ($conns) { $pids = $conns | Select-Object -ExpandProperty OwningProcess -Unique; foreach ($pidToKill in $pids) { Stop-Process -Id $pidToKill -Force -ErrorAction SilentlyContinue; Write-Host ('[已停止] 端口 ' + $port + ' (PID ' + $pidToKill + ')') } } else { Write-Host ('[未运行] 端口 ' + $port) } }"

echo.
echo 完成！如需重新启动，请双击「启动系统.bat」。
pause
