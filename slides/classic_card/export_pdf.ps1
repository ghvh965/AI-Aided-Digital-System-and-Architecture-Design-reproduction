param(
    [string]$Pptx = (Join-Path $PSScriptRoot "Review_team12.pptx"),
    [string]$Pdf  = (Join-Path $PSScriptRoot "Review_team12.pdf")
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $Pptx)) {
    throw "PPTX not found: $Pptx"
}
if (Test-Path -LiteralPath $Pdf) {
    Remove-Item -LiteralPath $Pdf -Force
}

$ppt = $null
$deck = $null
try {
    $ppt = New-Object -ComObject PowerPoint.Application
    # Open(FileName, ReadOnly, Untitled, WithWindow)
    $deck = $ppt.Presentations.Open($Pptx, $true, $false, $false)
    # ppSaveAsPDF = 32
    $deck.SaveAs($Pdf, 32)
    $deck.Close()
    $deck = $null
    Write-Output "Exported PDF: $Pdf"
}
finally {
    if ($deck -ne $null) {
        try { $deck.Close() } catch {}
    }
    if ($ppt -ne $null) {
        try { $ppt.Quit() } catch {}
        try { [System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt) | Out-Null } catch {}
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
