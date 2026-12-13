# Exportar.ps1 - Exporta el proyecto TIA completo para Claude (bloques, tipos, variables, pantallas, listas). Se lanza con Exportar.bat.
# TIA Portal CERRADO: se abre el proyecto sin interfaz, se compila en memoria (sin guardar) y se exporta.
param(
    [string]$Proyecto = "C:\Users\Rojo_2\Desktop\Escritorio\Llenadora aceite\TIA PORTAL V19\Llenadora_06_11_2026\Llenadora_06_11_2026.ap19",
    [string]$Destino = (Join-Path ([Environment]::GetFolderPath('Desktop')) "Export_Llenadora")
)
. (Join-Path $PSScriptRoot 'Comun_TIA.ps1')
[void](Cargar-Api $Proyecto)
$tia, $prj = Abrir-Proyecto $Proyecto
try {
    $plc, $hmi = Buscar-Software $prj
    $out = Join-Path $Destino ("{0}_{1}" -f $prj.Name, (Get-Date -Format "yyyyMMdd_HHmm")); New-Item -ItemType Directory -Force -Path $out | Out-Null
    $log = Join-Path $out "RESUMEN.txt"
    "Proyecto: $($prj.Path.FullName)  Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm')" | Out-File -LiteralPath $log -Encoding UTF8
    [void](Compilar $plc $log)   # en memoria: permite exportar bloques inconsistentes; no se guarda
    $opt = [Siemens.Engineering.ExportOptions]::WithDefaults
    $err = 0
    function Safe($s) { ($s -replace '[\\/:*?"<>|]', '_') }
    function Exp($o, $dir) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        try { $o.Export([System.IO.FileInfo](Join-Path $dir ((Safe $o.Name) + ".xml")), $opt) }
        catch { $script:err++; $t = "  !! $($o.Name): $($_.Exception.Message)"; Write-Host $t -ForegroundColor Yellow; $t | Out-File -LiteralPath $log -Append -Encoding UTF8 }
    }
    function Rec($grp, $prop, $dir) { foreach ($o in $grp.$prop) { if (-not ($o.PSObject.Properties['IsKnowHowProtected'] -and $o.IsKnowHowProtected)) { Exp $o $dir } }; foreach ($g in $grp.Groups) { Rec $g $prop (Join-Path $dir (Safe $g.Name)) } }
    $b = Join-Path $out ("PLC_" + (Safe $plc.Name))
    Write-Host "PLC: bloques, tipos y variables..." -ForegroundColor Cyan
    Rec $plc.BlockGroup 'Blocks' (Join-Path $b "Bloques"); Rec $plc.TypeGroup 'Types' (Join-Path $b "Tipos"); Rec $plc.TagTableGroup 'TagTables' (Join-Path $b "Variables")
    if ($hmi) {
        $h = Join-Path $out ("HMI_" + (Safe $hmi.Name))
        Write-Host "HMI: variables, pantallas, plantillas y listas..." -ForegroundColor Cyan
        function RecF($f, $prop, $dir) { foreach ($o in $f.$prop) { Exp $o $dir }; foreach ($s in $f.Folders) { RecF $s $prop (Join-Path $dir (Safe $s.Name)) } }
        try { RecF $hmi.TagFolder 'TagTables' (Join-Path $h "Variables") } catch { $err++ }
        try { RecF $hmi.ScreenFolder 'Screens' (Join-Path $h "Pantallas") } catch { $err++ }
        try { RecF $hmi.ScreenTemplateFolder 'ScreenTemplates' (Join-Path $h "Plantillas") } catch { $err++ }
        try { foreach ($o in $hmi.TextLists) { Exp $o (Join-Path $h "ListasTextos") } } catch { $err++ }
        try { foreach ($o in $hmi.GraphicLists) { Exp $o (Join-Path $h "ListasGraficos") } } catch { $err++ }
    }
    "Avisos: $err" | Out-File -LiteralPath $log -Append -Encoding UTF8
    Write-Host "`nTerminado: $out  (avisos: $err). Avisa a Claude." -ForegroundColor Green
} finally { try { $prj.Close() } catch {}; $tia.Dispose() }
