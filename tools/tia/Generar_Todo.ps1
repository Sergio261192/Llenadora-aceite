# Generar_Todo.ps1 - Carga en el proyecto TIA todo lo que hay en esta carpeta (lo genera Claude). Se lanza con Generar_Todo.bat.
# Igual que en CORBION: TIA Portal CERRADO, se abre el proyecto sin interfaz, se importa, se compila y SOLO SI NO HAY ERRORES se guarda.
#   - Copia de seguridad de lo que se sustituye: Backup_<fecha>\ (aqui).
#   - Orden: tipos (UDT) -> tablas de variables PLC -> bloques -> compilar PLC -> variables HMI -> listas de textos -> pantallas -> compilar HMI.
#   - Resultado: resultado_<fecha>.txt (aqui), con el SHA256 de cada XML importado. Mandar a Claude.
#   - NO carga nada en el PLC ni en la pantalla: la carga la hace Sergio desde TIA.
param(
    [string]$Proyecto = "C:\Users\Rojo_2\Desktop\Escritorio\Llenadora aceite\TIA PORTAL V19\Llenadora_06_11_2026\Llenadora_06_11_2026.ap19",
    [switch]$GuardarConErrores
)
. (Join-Path $PSScriptRoot 'Comun_TIA.ps1')
$aqui = $PSScriptRoot
$fecha = Get-Date -Format 'yyyyMMdd_HHmm'
$log = Join-Path $aqui "resultado_$fecha.txt"
"Generar_Todo  $(Get-Date -Format 'yyyy-MM-dd HH:mm')  Proyecto: $Proyecto  Paquete: $aqui" | Out-File -LiteralPath $log -Encoding UTF8

# --- XML de la carpeta, clasificados por su contenido -----------------------------------------
$items = foreach ($f in Get-ChildItem -LiteralPath $aqui -Filter *.xml) {
    [xml]$x = Get-Content -LiteralPath $f.FullName -Encoding UTF8
    $el = @($x.Document.ChildNodes | Where-Object { $_.NodeType -eq 'Element' -and $_.Name -notin 'Engineering', 'DocumentInfo' })[0]
    $tipo = switch -Wildcard ($el.Name) {
        'SW.Types.*' { 'UDT' } 'SW.Tags.PlcTagTable' { 'TablaPLC' } 'SW.Blocks.*' { 'Bloque' }
        'Hmi.Tag.TagTable' { 'TablaHMI' } 'Hmi.TextGraphicList.*' { 'Lista' } 'Hmi.Screen.Screen' { 'Pantalla' } default { $null }
    }
    if (-not $tipo) { Write-Host "  (se ignora $($f.Name): $($el.Name))" -ForegroundColor DarkGray; continue }
    [pscustomobject]@{ Tipo = $tipo; Nombre = $el.AttributeList.Name; Archivo = $f.FullName; Sha = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash }
}
if (-not $items) { throw "No hay XML para importar en $aqui" }
"`nArchivos (SHA256):" | Out-File -LiteralPath $log -Append -Encoding UTF8
foreach ($i in $items) { "  {0,-9} {1,-28} {2}" -f $i.Tipo, $i.Nombre, $i.Sha | Out-File -LiteralPath $log -Append -Encoding UTF8 }
Write-Host "Se importa:" -ForegroundColor Yellow; $items | ForEach-Object { Write-Host "  $($_.Tipo): $($_.Nombre)" }

[void](Cargar-Api $Proyecto)
$tia, $prj = Abrir-Proyecto $Proyecto
$guardado = $false; $errTotal = 0
try {
    $plc, $hmi = Buscar-Software $prj
    $opt = [Siemens.Engineering.ExportOptions]::WithDefaults
    $ov = [Siemens.Engineering.ImportOptions]::Override
    function FindIn($grp, $prop, $name) { $o = $grp.$prop.Find($name); if ($o) { return $o }; foreach ($g in $grp.Groups) { $r = FindIn $g $prop $name; if ($r) { return $r } } }
    function Existente($i) {
        switch ($i.Tipo) {
            'UDT' { FindIn $plc.TypeGroup 'Types' $i.Nombre } 'TablaPLC' { FindIn $plc.TagTableGroup 'TagTables' $i.Nombre }
            'Bloque' { FindIn $plc.BlockGroup 'Blocks' $i.Nombre }
            'TablaHMI' { if ($hmi) { $hmi.TagFolder.TagTables.Find($i.Nombre) } } 'Lista' { if ($hmi) { $hmi.TextLists.Find($i.Nombre) } }
            'Pantalla' { if ($hmi) { $hmi.ScreenFolder.Screens.Find($i.Nombre) } }
        }
    }
    if (@($items | Where-Object { $_.Tipo -in 'TablaHMI', 'Lista', 'Pantalla' }).Count -and -not $hmi) { throw "El paquete trae HMI pero el proyecto no tiene pantalla." }

    # Copia de seguridad
    $bk = Join-Path $aqui "Backup_$fecha"; New-Item -ItemType Directory -Force -Path $bk | Out-Null
    foreach ($i in $items) {
        $o = Existente $i
        if ($o) { try { $o.Export([System.IO.FileInfo](Join-Path $bk "$($i.Nombre).xml"), $opt) } catch { Write-Host "  Aviso: sin copia de $($i.Nombre) ($($_.Exception.Message))" -ForegroundColor Yellow } }
        else { Write-Host "  $($i.Nombre): nuevo" -ForegroundColor Cyan }
        $i | Add-Member -NotePropertyName Destino -NotePropertyValue $(if ($o) { $o.Parent } else { $null })
    }
    "Copia de seguridad: $bk" | Out-File -LiteralPath $log -Append -Encoding UTF8

    # Importar PLC
    # Se pasa el GRUPO y el nombre de la coleccion: si se pasara la coleccion, PowerShell la desenrolla en sus elementos
    function Imp($i, $grupo, $col) { Write-Host "Importando $($i.Tipo) $($i.Nombre)..."; [void]$grupo.$col.Import([System.IO.FileInfo]$i.Archivo, $ov) }
    foreach ($i in $items | Where-Object Tipo -eq 'UDT') { Imp $i $(if ($i.Destino) { $i.Destino } else { $plc.TypeGroup }) 'Types' }
    foreach ($i in $items | Where-Object Tipo -eq 'TablaPLC') { Imp $i $(if ($i.Destino) { $i.Destino } else { $plc.TagTableGroup }) 'TagTables' }
    foreach ($i in $items | Where-Object Tipo -eq 'Bloque') { Imp $i $(if ($i.Destino) { $i.Destino } else { $plc.BlockGroup }) 'Blocks' }
    "`nCompilacion:" | Out-File -LiteralPath $log -Append -Encoding UTF8
    $errTotal += Compilar $plc $log

    # Importar HMI (despues de compilar el PLC: las variables HMI apuntan a los DB)
    if ($hmi -and $errTotal -eq 0) {
        foreach ($i in $items | Where-Object Tipo -eq 'TablaHMI') { Imp $i $hmi.TagFolder 'TagTables' }
        foreach ($i in $items | Where-Object Tipo -eq 'Lista') { Imp $i $hmi 'TextLists' }
        foreach ($i in $items | Where-Object Tipo -eq 'Pantalla') { Imp $i $hmi.ScreenFolder 'Screens' }
        $errTotal += Compilar $hmi $log
    }

    if ($errTotal -eq 0 -or $GuardarConErrores) { $prj.Save(); $guardado = $true }
} catch {
    $errTotal++; Write-Host "FALLO: $($_.Exception.Message)" -ForegroundColor Red
    "FALLO: $($_.Exception.Message)" | Out-File -LiteralPath $log -Append -Encoding UTF8
} finally {
    try { $prj.Close() } catch {}; $tia.Dispose()
}
$fin = if ($guardado -and $errTotal -eq 0) { "OK: proyecto guardado. NO se ha cargado nada en el PLC." }
       elseif ($guardado) { "Guardado CON ERRORES (-GuardarConErrores)." }
       else { "NO se ha guardado nada (el proyecto queda como estaba)." }
$fin | Out-File -LiteralPath $log -Append -Encoding UTF8
Write-Host "`n$fin`nResultado: $log  -> mandaselo a Claude." -ForegroundColor $(if ($errTotal -eq 0) { 'Green' } else { 'Red' })
exit $(if ($errTotal -eq 0) { 0 } else { 1 })
