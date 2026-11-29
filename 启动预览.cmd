@echo off
start "" "http://127.0.0.1:8899/index.html"
node "%~dp0tools\serve.mjs" 8899
