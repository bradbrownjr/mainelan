@ECHO OFF
REM A dropped call can leave this behind. The BBS already lets in one caller at a time.
IF EXIST INUSE.FLG DEL INUSE.FLG
BRE.EXE
