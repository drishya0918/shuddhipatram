# Reads lines aloud with a voice already on this PC. In: JSON list of {file, ssml}. Out: one wav per line. Nothing is sent anywhere.
param($Lines, $Voice = "Zira")
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType = WindowsRuntime]
$as = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0].MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
$s = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$s.Voice = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | Where-Object { $_.DisplayName -like "*$Voice*" } | Select-Object -First 1
foreach ($l in (Get-Content $Lines -Raw -Encoding UTF8 | ConvertFrom-Json)) {
  $t = $as.Invoke($null, @($s.SynthesizeSsmlToStreamAsync($l.ssml))); $t.Wait(); $r = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($t.Result)
  $f = [System.IO.File]::Create($l.file); $r.CopyTo($f); $f.Close()
}
