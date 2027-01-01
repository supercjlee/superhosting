# 找照片原檔 find_photo.py

用一張截圖（可以有黑邊、狀態列），在電腦的資料夾裡找出原本那張照片。
比對的是「長得像不像」，所以原檔被縮放、重新壓縮、換格式，或截圖只截到中間正方形（像 Instagram 那樣），都找得到。

## 使用方式

1. 安裝 Python 3（Mac 通常已內建；Windows 到 python.org 下載，安裝時勾選「Add to PATH」）。
2. 安裝套件：
   ```
   pip install pillow pillow-heif
   ```
3. 把截圖和 `find_photo.py` 放在同一個地方，執行：
   - Mac：`python3 find_photo.py 截圖.png ~/Pictures`
   - Windows：`python find_photo.py 截圖.png "%USERPROFILE%\Pictures"`

   資料夾可以換成任何位置，例如外接硬碟或 NAS 的掛載路徑；子資料夾也會一起掃描。

## 看結果

會列出最像的 10 張。「差異」數字越小越像：

- 0–40：很可能就是這張
- 41–70：有點像，請自己看一下
- 70 以上：不是

加 `--top 30` 可以列更多張。
