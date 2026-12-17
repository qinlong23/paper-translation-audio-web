param(
  [Parameter(Mandatory=$true)][string]$InputJson,
  [Parameter(Mandatory=$true)][string]$Segments
)
# Windows SAPI; XML control sequences in document text must never be interpreted.
$ErrorActionPreference = 'Stop'
$voice = New-Object -ComObject SAPI.SpVoice
$voices = @($voice.GetVoices('Language=409') | ForEach-Object { $_ })
if (!$voices.Count) { throw 'Install a Windows English (US) desktop speech voice before rendering.' }
$voice.Voice = $voices[0]
$voice.Rate = 0
$items = @(Get-Content -LiteralPath $InputJson -Raw -Encoding UTF8 | ConvertFrom-Json)
for ($i=0; $i -lt $items.Count; $i++) {
    $item = $items[$i]
    $utterance = if ($item.spoken) { [string]$item.spoken } else { [string]$item.en }
    $file = Join-Path $Segments ('{0:D6}.wav' -f $i)
    $stream = New-Object -ComObject SAPI.SpFileStream
    $stream.Format.Type = 22
    $stream.Open($file, 3, $false)
    try {
        $voice.AudioOutputStream = $stream
        [void]$voice.Speak($utterance, 16)
    } finally { $stream.Close() }
}
Write-Output $voice.Voice.GetDescription()
