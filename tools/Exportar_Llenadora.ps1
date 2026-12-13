# Exportar_Llenadora.ps1  v2 (Issue #12 - linea base de entrada y palas)
# SOLO LEE el proyecto abierto en TIA V19 y lo exporta a una carpeta. No cambia nada del proyecto ni del PLC.
#  - Todos los bloques del PLC (OB/FB/FC/DB) en XML SimaticML, respetando las carpetas.
#  - Tipos de datos PLC (UDT) y tablas de variables del PLC.
#  - Tablas de variables, pantallas, plantillas y listas del HMI (si Openness lo permite con el KTP400).
#  - LISTA_BLOQUES.csv con numero, lenguaje y fechas de modificacion de cada bloque.
# Uso: Windows PowerShell 5.1, con TIA V19 abierto con el proyecto (offline):
#   powershell -ExecutionPolicy Bypass -File .\Exportar_Llenadora.ps1
# Por defecto crea Escritorio\Export_Llenadora\<proyecto>_<fecha>. Cambiala con -Destino "C:\ruta".
param([string]$Destino = (Join-Path ([Environment]::GetFolderPath('Desktop')) "Export_Llenadora"))
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -eq 'Core') { throw "Ejecuta este script en Windows PowerShell 5.1, no en PowerShell 7." }

# --- 1. API de Openness -----------------------------------------------------
$apiRoot = "C:\Program Files\Siemens\Automation\Portal V19\PublicAPI"
$cands = Get-ChildItem $apiRoot -Recurse -Filter "Siemens.Engineering.dll" -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match '\\V19\\' }
if (-not $cands) { throw "No se encuentra la API V19 de Openness en $apiRoot" }
$dll = $cands | Sort-Object { if ($_.FullName -match 'net48') { 0 } else { 1 } }, { $_.FullName.Length } | Select-Object -First 1
[void][System.Reflection.Assembly]::LoadFrom($dll.FullName)
Write-Host "API: $($dll.FullName)"

# --- 2. Instancia de TIA abierta ------------------------------------------------
$procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
if ($procs.Count -eq 0) { throw "No hay ninguna instancia de TIA Portal abierta." }
if ($procs.Count -gt 1) {
    for ($i = 0; $i -lt $procs.Count; $i++) { $pp = if ($procs[$i].ProjectPath) { $procs[$i].ProjectPath.FullName } else { "(sin proyecto)" }; Write-Host "[$i] $pp" }
    $proc = $procs[[int](Read-Host "Elige la instancia")]
} else { $proc = $procs[0] }
Write-Host "Conectando con TIA Portal (acepta el aviso de acceso en TIA si aparece)..."
$tia = $proc.Attach()
$project = $tia.Projects | Select-Object -First 1
if (-not $project) { throw "No hay ningun proyecto abierto." }
Write-Host "Proyecto: $($project.Name)" -ForegroundColor Yellow

$out = Join-Path $Destino ("{0}_{1}" -f $project.Name, (Get-Date -Format "yyyyMMdd_HHmm"))
New-Item -ItemType Directory -Force -Path $out | Out-Null
$opt = [Siemens.Engineering.ExportOptions]::WithDefaults
$errores = New-Object System.Collections.Generic.List[string]
function Safe-Name($s) { ($s -replace '[\\/:*?"<>|]', '_') }
function Export-Item($item, $dir) {
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $f = Join-Path $dir ((Safe-Name $item.Name) + ".xml")
    if (Test-Path $f) { Remove-Item $f -Force }
    try { $item.Export([System.IO.FileInfo]$f, $opt); return $true }
    catch { $errores.Add("$($item.Name): $($_.Exception.Message)"); Write-Host "  !! $($item.Name): $($_.Exception.Message)" -ForegroundColor Red; return $false }
}

# --- 3. PLC y HMI -------------------------------------------------------------------
$getSC = [Siemens.Engineering.IEngineeringServiceProvider].GetMethod("GetService").MakeGenericMethod([Siemens.Engineering.HW.Features.SoftwareContainer])
function Find-Software($items) { foreach ($di in $items) { $sc = $getSC.Invoke($di, $null); if ($sc -and $sc.Software) { $sc.Software }; Find-Software $di.DeviceItems } }
function Find-Devices($g) { foreach ($d in $g.Devices) { $d }; foreach ($s in $g.Groups) { Find-Devices $s } }
$devices = @($project.Devices) + @(foreach ($g in $project.DeviceGroups) { Find-Devices $g })
$soft = @(foreach ($dev in $devices) { Find-Software $dev.DeviceItems })
$plcs = @($soft | Where-Object { $_ -is [Siemens.Engineering.SW.PlcSoftware] })
$hmis = @($soft | Where-Object { $_.GetType().FullName -eq 'Siemens.Engineering.Hmi.HmiTarget' })
if ($plcs.Count -eq 0) { throw "No hay PLC en el proyecto." }

$lista = New-Object System.Collections.Generic.List[object]
foreach ($plc in $plcs) {
    $base = Join-Path $out ("PLC_" + (Safe-Name $plc.Name))
    Write-Host ""; Write-Host "PLC $($plc.Name): bloques..." -ForegroundColor Cyan
    function Export-Blocks($group, $dir) {
        foreach ($b in $group.Blocks) {
            $lang = try { "$($b.ProgrammingLanguage)" } catch { "" }
            $ok = $false
            if ($b.IsKnowHowProtected) { $errores.Add("$($b.Name): protegido con know-how, no se exporta") }
            else { $ok = Export-Item $b $dir }
            $lista.Add([pscustomobject]@{ Carpeta = $dir.Substring($out.Length); Nombre = $b.Name; Tipo = $b.GetType().Name; Numero = $b.Number
                Lenguaje = $lang; Consistente = $b.IsConsistent; Modificado = $b.ModifiedDate; CodigoModificado = $(try { $b.CodeModifiedDate } catch { "" }); Exportado = $ok })
            if ($ok) { Write-Host "  OK  $($b.Name)" -ForegroundColor Green }
        }
        foreach ($g in $group.Groups) { Export-Blocks $g (Join-Path $dir (Safe-Name $g.Name)) }
    }
    Export-Blocks $plc.BlockGroup (Join-Path $base "Bloques")

    Write-Host "PLC $($plc.Name): tipos de datos..." -ForegroundColor Cyan
    function Export-Types($group, $dir) { foreach ($t in $group.Types) { [void](Export-Item $t $dir) }; foreach ($g in $group.Groups) { Export-Types $g (Join-Path $dir (Safe-Name $g.Name)) } }
    Export-Types $plc.TypeGroup (Join-Path $base "Tipos")

    Write-Host "PLC $($plc.Name): tablas de variables..." -ForegroundColor Cyan
    function Export-Tags($group, $dir) { foreach ($t in $group.TagTables) { [void](Export-Item $t $dir) }; foreach ($g in $group.Groups) { Export-Tags $g (Join-Path $dir (Safe-Name $g.Name)) } }
    Export-Tags $plc.TagTableGroup (Join-Path $base "Variables")
}

foreach ($hmi in $hmis) {
    Write-Host ""; Write-Host "HMI $($hmi.Name): tablas de variables (si falla, no pasa nada)..." -ForegroundColor Cyan
    try {
        function Export-HmiTags($folder, $dir) { foreach ($t in $folder.TagTables) { [void](Export-Item $t $dir) }; foreach ($f in $folder.Folders) { Export-HmiTags $f (Join-Path $dir (Safe-Name $f.Name)) } }
        Export-HmiTags $hmi.TagFolder (Join-Path $out ("HMI_" + (Safe-Name $hmi.Name) + "\Variables"))
    } catch { $errores.Add("HMI $($hmi.Name): $($_.Exception.Message)") }
    Write-Host "HMI $($hmi.Name): pantallas, plantillas, listas de textos y graficos (si falla, no pasa nada)..." -ForegroundColor Cyan
    $hbase = Join-Path $out ("HMI_" + (Safe-Name $hmi.Name))
    try {
        function Export-Screens($folder, $dir) { foreach ($sc in $folder.Screens) { [void](Export-Item $sc $dir) }; foreach ($f in $folder.Folders) { Export-Screens $f (Join-Path $dir (Safe-Name $f.Name)) } }
        Export-Screens $hmi.ScreenFolder (Join-Path $hbase "Pantallas")
    } catch { $errores.Add("HMI pantallas: $($_.Exception.Message)") }
    try {
        function Export-Templates($folder, $dir) { foreach ($tp in $folder.ScreenTemplates) { [void](Export-Item $tp $dir) }; foreach ($f in $folder.Folders) { Export-Templates $f (Join-Path $dir (Safe-Name $f.Name)) } }
        Export-Templates $hmi.ScreenTemplateFolder (Join-Path $hbase "Plantillas")
    } catch { $errores.Add("HMI plantillas: $($_.Exception.Message)") }
    try { foreach ($tl in $hmi.TextLists) { [void](Export-Item $tl (Join-Path $hbase "ListasTextos")) } } catch { $errores.Add("HMI listas de textos: $($_.Exception.Message)") }
    try { foreach ($gl in $hmi.GraphicLists) { [void](Export-Item $gl (Join-Path $hbase "ListasGraficos")) } } catch { $errores.Add("HMI listas de graficos: $($_.Exception.Message)") }
}

# --- 4. Resumen -----------------------------------------------------------------------
$lista | Export-Csv (Join-Path $out "LISTA_BLOQUES.csv") -NoTypeInformation -Encoding UTF8 -Delimiter ';'
@("Proyecto: $($project.Name)", "Ruta: $($project.Path.FullName)", "Fecha export: $(Get-Date -Format 'yyyy-MM-dd HH:mm')",
  "Bloques: $($lista.Count)  No exportados/avisos: $($errores.Count)", "") + $errores | Out-File (Join-Path $out "RESUMEN.txt") -Encoding UTF8
Write-Host ""
Write-Host "Terminado. Carpeta: $out" -ForegroundColor Green
if ($errores.Count) { Write-Host "Hay $($errores.Count) avisos: mira RESUMEN.txt (un bloque inconsistente se exporta tras compilar)." -ForegroundColor Yellow }
