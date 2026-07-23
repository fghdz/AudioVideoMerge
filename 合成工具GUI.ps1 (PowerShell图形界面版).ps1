Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ffmpeg = Join-Path $scriptDir "ffmpeg.exe"

$form = New-Object System.Windows.Forms.Form
$form.Text = "音视频合成工具"
$form.Size = New-Object System.Drawing.Size(680, 520)
$form.StartPosition = "CenterScreen"
$form.Font = New-Object System.Drawing.Font("Microsoft YaHei", 10)
$form.MaximizeBox = $false
$form.FormBorderStyle = "FixedSingle"

$title = New-Object System.Windows.Forms.Label
$title.Text = "音视频合成工具"
$title.Font = New-Object System.Drawing.Font("Microsoft YaHei", 16, [System.Drawing.FontStyle]::Bold)
$title.Size = New-Object System.Drawing.Size(630, 40)
$title.Location = New-Object System.Drawing.Point(20, 15)
$title.TextAlign = "MiddleCenter"
$form.Controls.Add($title)

$modeLabel = New-Object System.Windows.Forms.Label
$modeLabel.Text = "选择模式："
$modeLabel.Location = New-Object System.Drawing.Point(20, 65)
$modeLabel.Size = New-Object System.Drawing.Size(100, 25)
$form.Controls.Add($modeLabel)

$modeCombo = New-Object System.Windows.Forms.ComboBox
$modeCombo.Location = New-Object System.Drawing.Point(120, 63)
$modeCombo.Size = New-Object System.Drawing.Size(200, 25)
$modeCombo.DropDownStyle = "DropDownList"
$modeCombo.Items.AddRange(@("处理整个目录", "选择单个文件"))
$modeCombo.SelectedIndex = 0
$form.Controls.Add($modeCombo)

$fileGroup = New-Object System.Windows.Forms.GroupBox
$fileGroup.Text = "文件选择"
$fileGroup.Location = New-Object System.Drawing.Point(15, 100)
$fileGroup.Size = New-Object System.Drawing.Size(635, 130)
$form.Controls.Add($fileGroup)

$videoLabel = New-Object System.Windows.Forms.Label
$videoLabel.Text = "视频(.mp4)："
$videoLabel.Location = New-Object System.Drawing.Point(15, 28)
$videoLabel.Size = New-Object System.Drawing.Size(120, 25)
$fileGroup.Controls.Add($videoLabel)

$videoBox = New-Object System.Windows.Forms.TextBox
$videoBox.Location = New-Object System.Drawing.Point(135, 26)
$videoBox.Size = New-Object System.Drawing.Size(380, 25)
$videoBox.ReadOnly = $true
$fileGroup.Controls.Add($videoBox)

$videoBtn = New-Object System.Windows.Forms.Button
$videoBtn.Text = "选择..."
$videoBtn.Location = New-Object System.Drawing.Point(525, 24)
$videoBtn.Size = New-Object System.Drawing.Size(90, 28)
$videoBtn.Add_Click({
    $ofd = New-Object System.Windows.Forms.OpenFileDialog
    $ofd.Filter = "视频文件 (*.mp4)|*.mp4|所有文件 (*.*)|*.*"
    if ($ofd.ShowDialog() -eq "OK") { $videoBox.Text = $ofd.FileName }
})
$fileGroup.Controls.Add($videoBtn)

$audioLabel = New-Object System.Windows.Forms.Label
$audioLabel.Text = "音频(.mp3)："
$audioLabel.Location = New-Object System.Drawing.Point(15, 65)
$audioLabel.Size = New-Object System.Drawing.Size(120, 25)
$fileGroup.Controls.Add($audioLabel)

$audioBox = New-Object System.Windows.Forms.TextBox
$audioBox.Location = New-Object System.Drawing.Point(135, 63)
$audioBox.Size = New-Object System.Drawing.Size(380, 25)
$audioBox.ReadOnly = $true
$fileGroup.Controls.Add($audioBox)

$audioBtn = New-Object System.Windows.Forms.Button
$audioBtn.Text = "选择..."
$audioBtn.Location = New-Object System.Drawing.Point(525, 61)
$audioBtn.Size = New-Object System.Drawing.Size(90, 28)
$audioBtn.Add_Click({
    $ofd = New-Object System.Windows.Forms.OpenFileDialog
    $ofd.Filter = "音频文件 (*.mp3)|*.mp3|所有文件 (*.*)|*.*"
    if ($ofd.ShowDialog() -eq "OK") { $audioBox.Text = $ofd.FileName }
})
$fileGroup.Controls.Add($audioBtn)

$videoBox.AllowDrop = $true
$videoBox.Add_DragEnter({ $_.Effect = "Copy" })
$videoBox.Add_DragDrop({
    if ($_.Data.GetDataPresent([System.Windows.Forms.DataFormats]::FileDrop)) {
        foreach ($f in $_.Data.GetData([System.Windows.Forms.DataFormats]::FileDrop)) { if ($f -like "*.mp4") { $videoBox.Text = $f; break } }
    }
})
$audioBox.AllowDrop = $true
$audioBox.Add_DragEnter({ $_.Effect = "Copy" })
$audioBox.Add_DragDrop({
    if ($_.Data.GetDataPresent([System.Windows.Forms.DataFormats]::FileDrop)) {
        foreach ($f in $_.Data.GetData([System.Windows.Forms.DataFormats]::FileDrop)) { if ($f -like "*.mp3") { $audioBox.Text = $f; break } }
    }
})

$dirGroup = New-Object System.Windows.Forms.GroupBox
$dirGroup.Text = "目标文件夹"
$dirGroup.Location = New-Object System.Drawing.Point(15, 240)
$dirGroup.Size = New-Object System.Drawing.Size(635, 60)
$form.Controls.Add($dirGroup)

$outDirBox = New-Object System.Windows.Forms.TextBox
$outDirBox.Location = New-Object System.Drawing.Point(15, 25)
$outDirBox.Size = New-Object System.Drawing.Size(500, 25)
$outDirBox.Text = $scriptDir
$dirGroup.Controls.Add($outDirBox)

$outDirBtn = New-Object System.Windows.Forms.Button
$outDirBtn.Text = "浏览..."
$outDirBtn.Location = New-Object System.Drawing.Point(525, 23)
$outDirBtn.Size = New-Object System.Drawing.Size(90, 28)
$outDirBtn.Add_Click({
    $fbd = New-Object System.Windows.Forms.FolderBrowserDialog
    $fbd.SelectedPath = $outDirBox.Text
    if ($fbd.ShowDialog() -eq "OK") { $outDirBox.Text = $fbd.SelectedPath }
})
$dirGroup.Controls.Add($outDirBtn)

$logBox = New-Object System.Windows.Forms.RichTextBox
$logBox.Location = New-Object System.Drawing.Point(15, 315)
$logBox.Size = New-Object System.Drawing.Size(635, 110)
$logBox.ReadOnly = $true
$logBox.BackColor = [System.Drawing.Color]::FromArgb(30, 30, 30)
$logBox.ForeColor = [System.Drawing.Color]::Lime
$logBox.Font = New-Object System.Drawing.Font("Consolas", 9)
$logBox.Text = "就绪，请选择模式并开始合成...`r`n"
$form.Controls.Add($logBox)

function Write-Log { param($msg)
    $logBox.AppendText("$msg`r`n"); $logBox.SelectionStart = $logBox.Text.Length; $logBox.ScrollToCaret()
    [System.Windows.Forms.Application]::DoEvents()
}

$startBtn = New-Object System.Windows.Forms.Button
$startBtn.Text = "开始合成"
$startBtn.Location = New-Object System.Drawing.Point(15, 440)
$startBtn.Size = New-Object System.Drawing.Size(150, 35)
$startBtn.BackColor = [System.Drawing.Color]::FromArgb(0, 150, 50)
$startBtn.ForeColor = [System.Drawing.Color]::White
$startBtn.Font = New-Object System.Drawing.Font("Microsoft YaHei", 10, [System.Drawing.FontStyle]::Bold)
$startBtn.Add_Click({
    $startBtn.Enabled = $false; $logBox.Clear()
    $mode = $modeCombo.SelectedIndex
    if ($mode -eq 0) {
        $dir = $outDirBox.Text
        if (-not (Test-Path $dir)) { Write-Log "目录不存在：$dir"; $startBtn.Enabled = $true; return }
        $mp4Files = @(Get-ChildItem $dir -Filter "*.mp4" -File | Where-Object { $_.BaseName -notmatch '\(合成\)' })
        $pairs = @()
        foreach ($mp4 in $mp4Files) {
            $mp3Path = Join-Path $dir "$($mp4.BaseName).mp3"
            if (Test-Path $mp3Path) { $pairs += @{ Base = $mp4.BaseName; Video = $mp4.FullName; Audio = $mp3Path } }
        }
        if ($pairs.Count -eq 0) { Write-Log "未找到匹配文件"; $startBtn.Enabled = $true; return }
        Write-Log "找到 $($pairs.Count) 对待合成文件："
        $success = 0; $fail = 0
        foreach ($p in $pairs) {
            $outPath = Join-Path $dir "$($p.Base)(合成).mp4"
            Write-Log "$($p.Base)..."
            & $ffmpeg -i $p.Video -i $p.Audio -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 -shortest -y $outPath 2>&1 | Out-Null
            if ((Test-Path $outPath) -and ((Get-Item $outPath).Length -gt 0)) {
                $sizeKB = [math]::Round((Get-Item $outPath).Length / 1KB)
                Write-Log "  OK! $sizeKB KB"; $success++
            } else { Write-Log "  失败"; $fail++ }
        }
        Write-Log "完成！成功 $success 个，失败 $fail 个"
    } else {
        $video = $videoBox.Text; $audio = $audioBox.Text
        if (-not $video -or -not $audio) { Write-Log "请先选择文件"; $startBtn.Enabled = $true; return }
        $base = [System.IO.Path]::GetFileNameWithoutExtension($video)
        $outDir = $outDirBox.Text; New-Item -ItemType Directory -Path $outDir -Force -ErrorAction SilentlyContinue | Out-Null
        $outPath = Join-Path $outDir "$base(合成).mp4"
        Write-Log "正在合成..."
        & $ffmpeg -i $video -i $audio -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 -shortest -y $outPath 2>&1 | Out-Null
        if ((Test-Path $outPath) -and ((Get-Item $outPath).Length -gt 0)) {
            $sizeKB = [math]::Round((Get-Item $outPath).Length / 1KB)
            Write-Log "合成成功！($sizeKB KB)"
        } else { Write-Log "合成失败" }
    }
    $startBtn.Enabled = $true
})
$form.Controls.Add($startBtn)

$openBtn = New-Object System.Windows.Forms.Button
$openBtn.Text = "打开目录"
$openBtn.Location = New-Object System.Drawing.Point(180, 440)
$openBtn.Size = New-Object System.Drawing.Size(120, 35)
$openBtn.Add_Click({ $dir = $outDirBox.Text; if (Test-Path $dir) { Invoke-Item $dir } })
$form.Controls.Add($openBtn)

$form.ShowDialog() | Out-Null
