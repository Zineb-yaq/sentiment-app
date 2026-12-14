# Outils du TP7. A charger dans chaque terminal : . .\outils_tp7.ps1
# Ce fichier reste en ASCII : PowerShell 5.1 lit mal l'UTF-8 sans BOM.

$RagUrl = "http://localhost:8000/v1/rag"

function Invoke-JsonUtf8 {
    # PowerShell 5.1 encode et decode mal les accents : on passe par des octets UTF-8.
    param([string]$Uri, [string]$Method = "Get", $Corps)
    $p = @{ Uri = $Uri; Method = $Method; UseBasicParsing = $true; TimeoutSec = 300 }
    if ($null -ne $Corps) {
        $p.Body = [System.Text.Encoding]::UTF8.GetBytes(($Corps | ConvertTo-Json -Depth 6 -Compress))
        $p.ContentType = "application/json; charset=utf-8"
    }
    $r = Invoke-WebRequest @p
    [System.Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
}

function Get-RagStats { Invoke-JsonUtf8 "$RagUrl/stats" | ConvertFrom-Json }

function Ask-Rag {
    param([Parameter(Mandatory)][string]$Question, [string]$Tp, [int]$K = 4, [switch]$Brut)
    $corps = @{ question = $Question; k = $K }
    if ($Tp) { $corps.tp = $Tp }
    $json = Invoke-JsonUtf8 "$RagUrl/ask" "Post" $corps
    if ($Brut) { return $json }
    $r = $json | ConvertFrom-Json
    Write-Output $r.reponse
    Write-Output "  hors_corpus=$($r.hors_corpus)  llm_appele=$($r.llm_appele)  citations rejetees=$(@($r.citations_rejetees).Count)"
    foreach ($c in $r.citations) { Write-Output "  [$($c.source)] $($c.extrait)" }
}

function Ask-Llm {
    param([Parameter(Mandatory)][string]$Question, [string]$Modele = "qwen2.5:3b")
    $corps = @{ model = $Modele; temperature = 0; messages = @(@{ role = "user"; content = $Question }) }
    (Invoke-JsonUtf8 "http://localhost:11434/v1/chat/completions" "Post" $corps | ConvertFrom-Json).choices[0].message.content
}

function Test-Ollama {
    try { (Invoke-JsonUtf8 "http://localhost:11434/api/tags" | ConvertFrom-Json).models | ForEach-Object { $_.name } }
    catch { Write-Warning "Ollama ne repond pas : lancez l'application Ollama." }
}
