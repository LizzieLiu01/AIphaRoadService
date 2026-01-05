from pyproj import Proj, Transformer
import math
from pyproj import Transformer

# Transformer: WGS84 -> 平面 (等距方位或其他局部投影)
transformer = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)  # 3857 是 Web Mercator

x, y = transformer.transform(126.6052841506825, 43.801477827444785)
print(f"x = {x:.3f}, y = {y:.3f}")
x1, y1 = transformer.transform(126.60543,43.801511)
print(f"x = {x1:.3f}, y = {y1:.3f}")
distance = math.sqrt((x1 - x)**2 + (y1 - y)**2)
print(f"Distance = {distance:.3f} meters")