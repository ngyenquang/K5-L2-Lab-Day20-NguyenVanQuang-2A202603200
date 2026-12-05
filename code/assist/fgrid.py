"""Phóng to 1 vùng ảnh, kẻ lưới 5 px (đậm mỗi 10 px) để đọc toạ độ khi đo tay box/keyframe.
python code/assist/fgrid.py CLIP FRAME x1,y1,x2,y2 TÊN_RA SCALE   -> assist_out/TÊN_RA.jpg"""
import sys, cv2
from lanes_common import img
from annio import OUT
clip, f, box, out, sc = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], float(sys.argv[5])
x1, y1, x2, y2 = map(int, box.split(","))
im = cv2.resize(img(clip, f)[y1:y2, x1:x2], None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST)
for x in range((x1 // 5 + 1) * 5, x2, 5):
    X = int((x - x1) * sc); cv2.line(im, (X, 0), (X, im.shape[0]), (0, 255, 255) if x % 10 == 0 else (0, 110, 110), 1)
    if x % 10 == 0: cv2.putText(im, str(x), (X + 1, 10), 0, 0.33, (0, 255, 255), 1)
for y in range((y1 // 5 + 1) * 5, y2, 5):
    Y = int((y - y1) * sc); cv2.line(im, (0, Y), (im.shape[1], Y), (255, 0, 255) if y % 10 == 0 else (110, 0, 110), 1)
    if y % 10 == 0: cv2.putText(im, str(y), (1, Y - 1), 0, 0.33, (255, 0, 255), 1)
OUT.mkdir(exist_ok=True); cv2.imwrite(str(OUT / f"{out}.jpg"), im)
