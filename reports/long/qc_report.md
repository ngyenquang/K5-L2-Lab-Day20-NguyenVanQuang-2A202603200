# AutoQC

**WARNING** · 4 clip · 80 frame

Số frame có nhãn dùng nội suy xấp xỉ để rà nhanh. WARNING cần người gán kiểm tra trên CVAT.

## c01 · PASS

| Lớp | Track | Nhãn theo frame |
|---|---:|---:|
| lane | 1 | 12 |
| drivable | 1 | 20 |
| traffic_light | 5 | 45 |
| traffic_sign | 4 | 48 |
| crosswalk | 1 | 9 |


## c02 · WARNING

| Lớp | Track | Nhãn theo frame |
|---|---:|---:|
| lane | 1 | 9 |
| drivable | 1 | 20 |
| traffic_light | 4 | 43 |
| traffic_sign | 2 | 40 |
| crosswalk | 0 | 0 |

- **WARNING SHORT_TRACK** · track 4 (traffic_light): only 2 visible frame(s).

## c03 · WARNING

| Lớp | Track | Nhãn theo frame |
|---|---:|---:|
| lane | 0 | 0 |
| drivable | 0 | 0 |
| traffic_light | 5 | 47 |
| traffic_sign | 6 | 78 |
| crosswalk | 1 | 20 |

- **WARNING BOX_JUMP** · track 5 (traffic_light): review abrupt motion or an ID switch.
- **WARNING SHORT_TRACK** · track 10 (traffic_light): only 2 visible frame(s).
- **WARNING NESTED_BOX** · traffic_light tracks 0, 5: one box nearly contains the other at frames [12].

## c04 · WARNING

| Lớp | Track | Nhãn theo frame |
|---|---:|---:|
| lane | 2 | 28 |
| drivable | 1 | 2 |
| traffic_light | 4 | 25 |
| traffic_sign | 3 | 32 |
| crosswalk | 0 | 0 |

- **WARNING SHORT_TRACK** · track 3 (traffic_light): only 2 visible frame(s).
- **WARNING SHORT_TRACK** · track 7 (drivable): only 2 visible frame(s).
- **WARNING NESTED_BOX** · traffic_light tracks 2, 3: one box nearly contains the other at frames [8].
- **WARNING NESTED_BOX** · traffic_light tracks 2, 6: one box nearly contains the other at frames [17].
