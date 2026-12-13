# Comun_TIA.ps1 - funciones comunes de Generar_Todo.ps1 y Exportar.ps1 (TIA Openness, Windows PowerShell 5.1).
# Abre el proyecto SIN interfaz (como CORBION): TIA Portal tiene que estar CERRADO.
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -eq 'Core') { throw "Ejecuta con Windows PowerShell 5.1 (el .bat ya lo hace), no con PowerShell 7." }

function Cargar-Api($apPath) {
    if ($apPath -notmatch '\.ap(\d+)$') { throw "No es un proyecto TIA (.apNN): $apPath" }
    $v = $Matches[1]
    $root = "C:\Program Files\Siemens\Automation\Portal V$v\PublicAPI"
    $dll = Get-ChildItem $root -Recurse -Filter "Siemens.Engineering.dll" -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -match "\\V$v\\" } |
        Sort-Object { if ($_.FullName -match 'net48') { 0 } else { 1 } }, { $_.FullName.Length } | Select-Object -First 1
    if (-not $dll) { throw "No se encuentra la API de Openness V$v en $root" }
    foreach ($f in Get-ChildItem $dll.DirectoryName -Filter "Siemens.Engineering*.dll" | Where-Object { $_.Name -notmatch 'AddIn' }) {
        try { [void][System.Reflection.Assembly]::LoadFrom($f.FullName) } catch {}
    }
    return $v
}

function Abrir-Proyecto($apPath) {
    if (-not (Test-Path -LiteralPath $apPath)) { throw "No existe el proyecto: $apPath" }
    $full = (Resolve-Path -LiteralPath $apPath).Path
    foreach ($p in @([Siemens.Engineering.TiaPortal]::GetProcesses())) {
        if ($p.ProjectPath -and $p.ProjectPath.FullName -eq $full) { throw "El proyecto esta abierto en TIA Portal. Cierra TIA y vuelve a hacer doble clic." }
    }
    Write-Host "Abriendo TIA Portal sin interfaz (tarda un poco)..." -ForegroundColor Cyan
    $tia = New-Object Siemens.Engineering.TiaPortal([Siemens.Engineering.TiaPortalMode]::WithoutUserInterface)
    try { $prj = $tia.Projects.Open([System.IO.FileInfo]$full) }
    catch { $tia.Dispose(); throw "No se pudo abrir el proyecto (si TIA esta abierto con el, cierralo): $($_.Exception.Message)" }
    Write-Host "Proyecto: $($prj.Name)" -ForegroundColor Yellow
    return @($tia, $prj)
}

function Buscar-Software($prj) {
    $getSC = [Siemens.Engineering.IEngineeringServiceProvider].GetMethod("GetService").MakeGenericMethod([Siemens.Engineering.HW.Features.SoftwareContainer])
    function FS($items) { foreach ($di in $items) { $sc = $getSC.Invoke($di, $null); if ($sc -and $sc.Software) { $sc.Software }; FS $di.DeviceItems } }
    function FD($g) { foreach ($d in $g.Devices) { $d }; foreach ($s in $g.Groups) { FD $s } }
    $devs = @($prj.Devices) + @(FD $prj.UngroupedDevicesGroup) + @(foreach ($g in $prj.DeviceGroups) { FD $g })
    $soft = @(foreach ($d in $devs) { FS $d.DeviceItems })
    $plc = @($soft | Where-Object { $_ -is [Siemens.Engineering.SW.PlcSoftware] }) | Select-Object -First 1
    $hmi = @($soft | Where-Object { $_.GetType().FullName -eq 'Siemens.Engineering.Hmi.HmiTarget' }) | Select-Object -First 1
    if (-not $plc) { throw "No hay PLC en el proyecto." }
    return @($plc, $hmi)
}

function Compilar($obj, $log) {
    if (-not $obj) { return 0 }
    Write-Host "Compilando $($obj.Name)..." -ForegroundColor Cyan
    $comp = [Siemens.Engineering.IEngineeringServiceProvider].GetMethod("GetService").MakeGenericMethod([Siemens.Engineering.Compiler.ICompilable]).Invoke($obj, $null)
    $res = $comp.Compile()
    function Msg($ms, $ind) {
        foreach ($m in $ms) {
            if ($m.State -ne 'Success' -and $m.Description) {
                Write-Host "$ind$($m.Path) $($m.Description)" -ForegroundColor $(if ("$($m.State)" -eq 'Error') { 'Red' } else { 'Yellow' })
                "$ind[$($m.State)] $($m.Path) $($m.Description)" | Out-File -LiteralPath $log -Append -Encoding UTF8
            }
            Msg $m.Messages ($ind + "  ")
        }
    }
    Msg $res.Messages "  "
    $t = "$($obj.Name): $($res.State) - $($res.ErrorCount) errores, $($res.WarningCount) avisos"
    Write-Host $t -ForegroundColor $(if ($res.ErrorCount -gt 0) { 'Red' } else { 'Green' })
    $t | Out-File -LiteralPath $log -Append -Encoding UTF8
    return $res.ErrorCount
}
