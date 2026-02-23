pyinstaller main.py --name tcb --windowed -y --distpath ./output -i .\assets\icon.ico;

if (Test-Path .\output\tcb\assets -PathType Leaf) {
    Remove-Item .\output\tcb\assets -Force
}
Copy-Item .\assets .\output\tcb\ -Recurse -Force
copy .\Dev.md .\output\tcb -Force