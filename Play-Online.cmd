@echo off
pushd "%~dp0"
python -X utf8 online\client.py %*
pause
popd
