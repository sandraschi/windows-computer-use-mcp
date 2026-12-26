; Kill UI + backend before install/uninstall (backend locks resources/*.exe).
!macro KillWindowsComputerUseFleetProcesses
  DetailPrint "Stopping windows-computer-use-mcp processes..."
  ExecWait 'taskkill /F /IM windows-computer-use-backend.exe /T' $0
  ExecWait 'taskkill /F /IM windows-computer-use-operator.exe /T' $0
  !if "${INSTALLMODE}" == "currentUser"
    nsis_tauri_utils::KillProcessCurrentUser "windows-computer-use-backend.exe"
    Pop $0
    nsis_tauri_utils::KillProcessCurrentUser "windows-computer-use-operator.exe"
    Pop $0
  !else
    nsis_tauri_utils::KillProcess "windows-computer-use-backend.exe"
    Pop $0
    nsis_tauri_utils::KillProcess "windows-computer-use-operator.exe"
    Pop $0
  !endif
  Sleep 2000
!macroend

!macro NSIS_HOOK_PREINSTALL
  !insertmacro KillWindowsComputerUseFleetProcesses
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  !insertmacro KillWindowsComputerUseFleetProcesses
!macroend
