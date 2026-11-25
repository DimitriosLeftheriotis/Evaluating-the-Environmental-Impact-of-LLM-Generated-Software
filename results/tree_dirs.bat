@echo off
setlocal EnableDelayedExpansion

echo %CD%
call :Tree "%CD%" ""
goto :eof

:Tree
set "folder=%~1"
set "prefix=%~2"

for /d %%D in ("%folder%\*") do (
    echo !prefix!+-- %%~nxD
    call :Tree "%%~fD" "!prefix!^|   "
)

exit /b