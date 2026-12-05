@echo off
rem  Loads the game program (work\disc\SLPS_251.61) into a Ghidra project out\ghidra\yamato.gpr
rem  and analyses it (portable Ghidra 12.1.4 + Java 21 + Emotion Engine add-on in devtools\).
rem  $gp = 0x654BF0 (from the program's .reginfo). Console only, no windows.
setlocal
cd /d "%~dp0..\.."
for /d %%J in ("%CD%\..\Game 1\devtools\jdk-21*") do set "JAVA_HOME=%%J"
set "GHIDRA=%CD%\..\Game 1\devtools\ghidra_12.1.4_PUBLIC"
set "PROGRAM=%CD%\work\disc\SLPS_251.61"
if not exist "out\ghidra" mkdir "out\ghidra"
call "%GHIDRA%\support\analyzeHeadless.bat" "%CD%\out\ghidra" yamato ^
    -import "%PROGRAM%" -overwrite -processor r5900:LE:32:default ^
    -scriptPath "%CD%\tools\re\ghidra" -preScript SetGp.java 0x654BF0 ^
    -postScript ProgramStats.java -log "%CD%\out\ghidra\import.log" || exit /b 1
exit /b 0
