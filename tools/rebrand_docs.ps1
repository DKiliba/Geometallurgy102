# Bulk rebrand documentation: DANALYTICA -> DANALYTICA
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$replacements = @(
    @('DANALYTICA', 'DANALYTICA'),
    @('DANALYTICA', 'DANALYTICA'),
    @('DANALYTICA', 'DANALYTICA'),
    @('DANALYTICA', 'DANALYTICA'),
    @('DANALYTICA', 'DANALYTICA'),
    @('localhost:5000', 'localhost:5000'),
    @('localhost:8501', 'localhost:8501'),
    @('localhost', 'localhost'),
    @('admin@localhost', 'danfordkiliba@gmail.com'),
    @('support@localhost', 'danfordkiliba@gmail.com'),
    @('danfordkiliba@gmail.com', 'danfordkiliba@gmail.com'),
    @('noreply@localhost', 'danfordkiliba@gmail.com')
)

$extensions = @('*.md', '*.txt', '*.bat', '*.ps1', '*.iss')
$skipDirs = @('.venv', 'backups', 'release', 'dist', 'build', '__pycache__', 'node_modules')

$count = 0
Get-ChildItem -Path $Root -Recurse -Include $extensions -File | Where-Object {
    $rel = $_.FullName.Substring($Root.Length)
    -not ($skipDirs | Where-Object { $rel -like "*\$_\*" })
} | ForEach-Object {
    $content = Get-Content $_.FullName -Raw -ErrorAction SilentlyContinue
    if (-not $content) { return }
    $original = $content
    foreach ($pair in $replacements) {
        $content = $content.Replace($pair[0], $pair[1])
    }
    if ($content -ne $original) {
        Set-Content -Path $_.FullName -Value $content -NoNewline
        $count++
    }
}
Write-Host "Updated $count documentation/build files."
