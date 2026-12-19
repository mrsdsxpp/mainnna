@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if exist "%~dp0bin\" set "PATH=%~dp0bin;%PATH%"
where ffmpeg.exe >nul 2>nul || goto :noffmpeg
where ffprobe.exe >nul 2>nul || goto :noffmpeg
where py.exe >nul 2>nul && py -3 -c "import sys; sys.exit(not (sys.version_info.major == 3 and sys.version_info.minor in range(10,100)))" >nul 2>nul && goto :usepy
where python.exe >nul 2>nul && python -c "import sys; sys.exit(not (sys.version_info.major == 3 and sys.version_info.minor in range(10,100)))" >nul 2>nul && goto :usepython
echo ClipDeck needs Python 3.10 or later. See README.md.
goto :failure
:usepy
py -3 "%~dp0server.py" %*
goto :done
:usepython
python "%~dp0server.py" %*
goto :done
:noffmpeg
echo ClipDeck needs ffmpeg.exe and ffprobe.exe in PATH or in the bin folder next to start.cmd.
echo Setup instructions: README.md.
:failure
set "rc=1"
goto :return
:done
set "rc=%errorlevel%"
:return
popd
if not "%rc%"=="0" if "%~1"=="" pause
exit /b %rc%
