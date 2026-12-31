"""Embedded CS2 competitive map profiles, NoMesh spatial safety envelopes & offline vector radar.

All calibration constants (`pos_x`, `pos_y`, `scale`, `verticalsections` / `z_cutoff`)
and 3D callout zone floor/ceiling envelopes are derived directly from official CS2
`ClientVersion=2000955` (`PatchVersion=1.42.0.2`, `VersionDate=Dec 16 2026`) `awpy-data`
geometry and callout convex volumes.

This module enables complete offline / NoMesh operation for all 7 competitive CS2 maps
(`de_dust2`, `de_mirage`, `de_inferno`, `de_nuke`, `de_ancient`, `de_anubis`, `de_train`)
even when neither `.mesh` BVH files nor official radar PNGs are cached locally.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

SUPPORTED_MAPS: tuple[str, ...] = (
    "de_dust2",
    "de_mirage",
    "de_inferno",
    "de_nuke",
    "de_ancient",
    "de_anubis",
    "de_train",
)

MAP_DATA_CLIENT_VERSION = 2000955
MAP_DATA_PATCH_VERSION = "1.42.0.2"
MAP_DATA_VERSION_DATE = "2026-12-16"

MAP_PROFILES: dict[str, dict[str, Any]] = {'de_dust2': {'map_name': 'de_dust2', 'display_name': '炙热沙城 II (Dust II)', 'cs2_client_version': 2000955, 'patch_version': '1.42.0.2', 'version_date': '2026-12-16', 'mesh_triangles_2000955': 239917, 'pos_x': -2476.0, 'pos_y': 3239.0, 'scale': 4.4, 'z_cutoff': None, 'has_lower_radar': False, 'verticalsections': None, 'solid_slab': None, 'world_bounds': (-2264.0, 1808.0, -1248.0, 3136.0, -232.0, 544.0), 'zones': [{'name': 'ARamp', 'x0': 1280.0, 'x1': 1640.0, 'y0': 2304.0, 'y1': 3088.0, 'floor_z': -32.0, 'ceil_z': 78.0, 'ceil_max_z': 868.8, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'BDoors', 'x0': -1344.0, 'x1': -744.0, 'y0': 2040.0, 'y1': 2720.0, 'floor_z': -95.0, 'ceil_z': 75.7, 'ceil_max_z': 854.7, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'BombsiteA', 'x0': 800.0, 'x1': 1288.0, 'y0': 2304.0, 'y1': 3096.0, 'floor_z': 95.9, 'ceil_z': 946.3, 'ceil_max_z': 976.8, 'indoor': False, 'layer': 'upper', 'site': 'A'}, {'name': 'BombsiteB', 'x0': -2208.0, 'x1': -1328.0, 'y0': 1800.0, 'y1': 3136.0, 'floor_z': 0.2, 'ceil_z': 850.4, 'ceil_max_z': 882.0, 'indoor': False, 'layer': 'upper', 'site': 'B'}, {'name': 'CTSpawn', 'x0': -256.0, 'x1': 536.0, 'y0': 1984.0, 'y1': 2568.0, 'floor_z': -129.3, 'ceil_z': 52.8, 'ceil_max_z': 53.8, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Catwalk', 'x0': -256.0, 'x1': 256.0, 'y0': 768.0, 'y1': 1600.0, 'floor_z': -0.4, 'ceil_z': 849.6, 'ceil_max_z': 851.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'ExtendedA', 'x0': 256.0, 'x1': 800.0, 'y0': 1960.0, 'y1': 2784.0, 'floor_z': 95.4, 'ceil_z': 945.5, 'ceil_max_z': 947.5, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Hole', 'x0': -1400.0, 'x1': -1232.0, 'y0': 2600.0, 'y1': 2720.0, 'floor_z': -32.0, 'ceil_z': 78.0, 'ceil_max_z': 113.0, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'LongA', 'x0': 1248.0, 'x1': 1792.0, 'y0': 784.0, 'y1': 2304.0, 'floor_z': -8.8, 'ceil_z': 842.1, 'ceil_max_z': 852.7, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'LongDoors', 'x0': 504.0, 'x1': 1272.0, 'y0': 192.0, 'y1': 1216.0, 'floor_z': 0.6, 'ceil_z': 850.6, 'ceil_max_z': 861.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'LowerTunnel', 'x0': -1232.0, 'x1': -512.0, 'y0': 1272.0, 'y1': 1544.0, 'floor_z': -113.3, 'ceil_z': 129.5, 'ceil_max_z': 133.3, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'MidDoors', 'x0': -744.0, 'x1': -256.0, 'y0': 1504.0, 'y1': 2608.0, 'floor_z': -126.6, 'ceil_z': 723.0, 'ceil_max_z': 760.9, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Middle', 'x0': -508.0, 'x1': -260.0, 'y0': 768.0, 'y1': 1504.0, 'floor_z': -131.9, 'ceil_z': -21.9, 'ceil_max_z': 737.6, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'OutsideLong', 'x0': 64.0, 'x1': 768.0, 'y0': -624.0, 'y1': 480.0, 'floor_z': -1.0, 'ceil_z': 845.4, 'ceil_max_z': 850.8, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'OutsideTunnel', 'x0': -2056.0, 'x1': -1208.0, 'y0': -128.0, 'y1': 704.0, 'floor_z': 0.4, 'ceil_z': 850.3, 'ceil_max_z': 858.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Pit', 'x0': 1272.0, 'x1': 1600.0, 'y0': 128.0, 'y1': 784.0, 'floor_z': -320.0, 'ceil_z': -160.3, 'ceil_max_z': -36.2, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'ShortStairs', 'x0': 256.0, 'x1': 512.0, 'y0': 1328.0, 'y1': 1960.0, 'floor_z': 0.7, 'ceil_z': 850.1, 'ceil_max_z': 907.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Side', 'x0': 1608.0, 'x1': 1808.0, 'y0': 312.0, 'y1': 1040.0, 'floor_z': -32.0, 'ceil_z': 78.0, 'ceil_max_z': 851.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TRamp', 'x0': -2264.0, 'x1': -1776.0, 'y0': -1072.0, 'y1': -96.0, 'floor_z': -32.0, 'ceil_z': 80.7, 'ceil_max_z': 591.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TSpawn', 'x0': -1784.0, 'x1': 536.0, 'y0': -1248.0, 'y1': -136.0, 'floor_z': -4.5, 'ceil_z': 845.8, 'ceil_max_z': 981.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TopofMid', 'x0': -760.0, 'x1': 64.0, 'y0': -616.0, 'y1': 768.0, 'floor_z': -2.6, 'ceil_z': 847.7, 'ceil_max_z': 857.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TunnelStairs', 'x0': -1280.0, 'x1': -1024.0, 'y0': 1032.0, 'y1': 1272.0, 'floor_z': -55.6, 'ceil_z': 402.4, 'ceil_max_z': 414.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'UnderA', 'x0': 536.0, 'x1': 1248.0, 'y0': 2008.0, 'y1': 2400.0, 'floor_z': -132.0, 'ceil_z': -22.0, 'ceil_max_z': 747.9, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'UpperTunnel', 'x0': -2200.0, 'x1': -1152.0, 'y0': 704.0, 'y1': 1800.0, 'floor_z': 31.5, 'ceil_z': 253.4, 'ceil_max_z': 415.9, 'indoor': True, 'layer': 'upper', 'site': ''}]}, 'de_mirage': {'map_name': 'de_mirage', 'display_name': '荒漠迷城 (Mirage)', 'cs2_client_version': 2000955, 'patch_version': '1.42.0.2', 'version_date': '2026-12-16', 'mesh_triangles_2000955': 73494, 'pos_x': -3230.0, 'pos_y': 1713.0, 'scale': 5.0, 'z_cutoff': None, 'has_lower_radar': False, 'verticalsections': None, 'solid_slab': None, 'world_bounds': (-2650.0, 1408.0, -2528.0, 896.0, -368.0, 70.5), 'zones': [{'name': 'Apartments', 'x0': -2075.0, 'x1': -1024.0, 'y0': 408.0, 'y1': 850.0, 'floor_z': -168.3, 'ceil_z': 79.8, 'ceil_max_z': 681.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'BackAlley', 'x0': -944.0, 'x1': -128.0, 'y0': 350.0, 'y1': 896.0, 'floor_z': -144.0, 'ceil_z': 261.9, 'ceil_max_z': 715.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'BombsiteA', 'x0': -775.0, 'x1': 176.0, 'y0': -2528.0, 'y1': -1320.0, 'floor_z': -175.9, 'ceil_z': 672.0, 'ceil_max_z': 682.9, 'indoor': False, 'layer': 'upper', 'site': 'A'}, {'name': 'BombsiteB', 'x0': -2650.0, 'x1': -1280.0, 'y0': -256.0, 'y1': 624.0, 'floor_z': -169.1, 'ceil_z': 682.0, 'ceil_max_z': 683.1, 'indoor': False, 'layer': 'upper', 'site': 'B'}, {'name': 'CTSpawn', 'x0': -2032.0, 'x1': -1056.0, 'y0': -2464.0, 'y1': -750.0, 'floor_z': -320.0, 'ceil_z': -189.0, 'ceil_max_z': 569.4, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Catwalk', 'x0': -1144.0, 'x1': 25.0, 'y0': -500.0, 'y1': 288.0, 'floor_z': -173.0, 'ceil_z': 373.2, 'ceil_max_z': 682.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Connector', 'x0': -800.0, 'x1': -544.0, 'y0': -1280.0, 'y1': -824.0, 'floor_z': -256.0, 'ceil_z': -73.3, 'ceil_max_z': -73.3, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'House', 'x0': -100.0, 'x1': 720.0, 'y0': 584.0, 'y1': 896.0, 'floor_z': -136.0, 'ceil_z': 23.8, 'ceil_max_z': 622.2, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Jungle', 'x0': -1272.0, 'x1': -808.0, 'y0': -1550.0, 'y1': -1240.0, 'floor_z': -168.0, 'ceil_z': 682.0, 'ceil_max_z': 682.8, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Ladder', 'x0': -1208.0, 'x1': -975.0, 'y0': -400.0, 'y1': -50.0, 'floor_z': -180.0, 'ceil_z': -22.6, 'ceil_max_z': 96.0, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Middle', 'x0': -1056.0, 'x1': 50.0, 'y0': -950.0, 'y1': -520.0, 'floor_z': -276.2, 'ceil_z': 412.7, 'ceil_max_z': 585.4, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'PalaceAlley', 'x0': 568.0, 'x1': 1250.0, 'y0': -1720.0, 'y1': -700.0, 'floor_z': -263.8, 'ceil_z': 586.3, 'ceil_max_z': 587.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'PalaceInterior', 'x0': 24.0, 'x1': 1375.0, 'y0': -2376.0, 'y1': -1288.0, 'floor_z': -168.0, 'ceil_z': 55.9, 'ceil_max_z': 55.9, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Scaffolding', 'x0': -48.0, 'x1': 152.0, 'y0': -2200.0, 'y1': -1856.0, 'floor_z': -40.0, 'ceil_z': 810.0, 'ceil_max_z': 811.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Shop', 'x0': -2375.0, 'x1': -1552.0, 'y0': -704.0, 'y1': -300.0, 'floor_z': -168.0, 'ceil_z': -8.2, 'ceil_max_z': -8.2, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'SideAlley', 'x0': 152.0, 'x1': 1080.0, 'y0': 8.0, 'y1': 656.0, 'floor_z': -260.7, 'ceil_z': 589.9, 'ceil_max_z': 670.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'SnipersNest', 'x0': -1325.0, 'x1': -1128.0, 'y0': -1175.0, 'y1': -456.0, 'floor_z': -168.0, 'ceil_z': -8.2, 'ceil_max_z': 20.7, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Stairs', 'x0': -525.0, 'x1': -400.0, 'y0': -1625.0, 'y1': -1304.0, 'floor_z': -176.8, 'ceil_z': -40.1, 'ceil_max_z': 810.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TRamp', 'x0': 208.0, 'x1': 536.0, 'y0': -1728.0, 'y1': -1424.0, 'floor_z': -263.4, 'ceil_z': -116.0, 'ceil_max_z': -16.9, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'TSpawn', 'x0': 1096.0, 'x1': 1408.0, 'y0': -1248.0, 'y1': 525.0, 'floor_z': -271.9, 'ceil_z': -161.9, 'ceil_max_z': 600.9, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TopofMid', 'x0': 24.0, 'x1': 500.0, 'y0': -950.0, 'y1': 16.0, 'floor_z': -272.0, 'ceil_z': -162.0, 'ceil_max_z': 542.5, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Truck', 'x0': -2400.0, 'x1': -2112.0, 'y0': 632.0, 'y1': 824.0, 'floor_z': -129.2, 'ceil_z': 721.6, 'ceil_max_z': 783.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Underpass', 'x0': -1056.0, 'x1': -375.0, 'y0': -488.0, 'y1': 475.0, 'floor_z': -367.6, 'ceil_z': -238.8, 'ceil_max_z': 60.5, 'indoor': False, 'layer': 'upper', 'site': ''}]}, 'de_inferno': {'map_name': 'de_inferno', 'display_name': '炼狱小镇 (Inferno)', 'cs2_client_version': 2000955, 'patch_version': '1.42.0.2', 'version_date': '2026-12-16', 'mesh_triangles_2000955': 547971, 'pos_x': -2087.0, 'pos_y': 3870.0, 'scale': 4.9, 'z_cutoff': None, 'has_lower_radar': False, 'verticalsections': None, 'solid_slab': None, 'world_bounds': (-1728.0, 2672.0, -772.0, 3596.0, -39.3, 408.7), 'zones': [{'name': 'Apartments', 'x0': -432.0, 'x1': 1936.0, 'y0': -708.0, 'y1': 364.0, 'floor_z': 108.1, 'ceil_z': 295.2, 'ceil_max_z': 432.9, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Arch', 'x0': 1536.0, 'x1': 2144.0, 'y0': 1004.0, 'y1': 1580.0, 'floor_z': 160.0, 'ceil_z': 411.9, 'ceil_max_z': 1009.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'BackAlley', 'x0': 448.0, 'x1': 960.0, 'y0': -772.0, 'y1': -324.0, 'floor_z': 88.0, 'ceil_z': 271.1, 'ceil_max_z': 938.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Balcony', 'x0': 916.0, 'x1': 2112.0, 'y0': -372.0, 'y1': -79.0, 'floor_z': 256.0, 'ceil_z': 1106.0, 'ceil_max_z': 1106.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Banana', 'x0': -48.0, 'x1': 1008.0, 'y0': 956.0, 'y1': 2236.0, 'floor_z': 112.0, 'ceil_z': 415.8, 'ceil_max_z': 986.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'BombsiteA', 'x0': 1600.0, 'x1': 2492.0, 'y0': -116.0, 'y1': 1188.0, 'floor_z': 124.1, 'ceil_z': 966.2, 'ceil_max_z': 1008.0, 'indoor': False, 'layer': 'upper', 'site': 'A'}, {'name': 'BombsiteB', 'x0': 32.0, 'x1': 992.0, 'y0': 2348.0, 'y1': 3596.0, 'floor_z': 146.0, 'ceil_z': 980.1, 'ceil_max_z': 1014.2, 'indoor': False, 'layer': 'upper', 'site': 'B'}, {'name': 'Bridge', 'x0': -434.0, 'x1': -309.0, 'y0': -279.0, 'y1': 20.0, 'floor_z': 192.1, 'ceil_z': 1042.1, 'ceil_max_z': 1042.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'CTSpawn', 'x0': 1641.0, 'x1': 2592.0, 'y0': 1596.0, 'y1': 2932.0, 'floor_z': 125.7, 'ceil_z': 974.1, 'ceil_max_z': 985.9, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Deck', 'x0': -112.0, 'x1': 248.0, 'y0': -32.0, 'y1': 156.0, 'floor_z': 200.0, 'ceil_z': 388.8, 'ceil_max_z': 1050.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Kitchen', 'x0': -256.0, 'x1': 48.0, 'y0': 44.0, 'y1': 364.0, 'floor_z': 192.1, 'ceil_z': 302.1, 'ceil_max_z': 321.4, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Library', 'x0': 2304.0, 'x1': 2672.0, 'y0': 1100.0, 'y1': 1564.0, 'floor_z': 158.5, 'ceil_z': 288.0, 'ceil_max_z': 305.3, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'LowerMid', 'x0': -1040.0, 'x1': -416.0, 'y0': -484.0, 'y1': 796.0, 'floor_z': -30.6, 'ceil_z': 816.8, 'ceil_max_z': 847.5, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Middle', 'x0': 56.0, 'x1': 1296.0, 'y0': 421.0, 'y1': 940.0, 'floor_z': 78.4, 'ceil_z': 928.6, 'ceil_max_z': 946.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Pit', 'x0': 2096.0, 'x1': 2624.0, 'y0': -516.0, 'y1': -20.0, 'floor_z': 93.2, 'ceil_z': 944.1, 'ceil_max_z': 948.2, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Quad', 'x0': 1341.0, 'x1': 1520.0, 'y0': -129.0, 'y1': 12.0, 'floor_z': 132.0, 'ceil_z': 261.1, 'ceil_max_z': 272.5, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Ruins', 'x0': 672.0, 'x1': 1616.0, 'y0': 2652.0, 'y1': 3452.0, 'floor_z': 124.1, 'ceil_z': 435.6, 'ceil_max_z': 975.4, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'SecondMid', 'x0': -624.0, 'x1': 964.0, 'y0': -260.0, 'y1': 408.0, 'floor_z': 21.4, 'ceil_z': 183.9, 'ceil_max_z': 804.8, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TRamp', 'x0': -544.0, 'x1': 24.0, 'y0': 780.0, 'y1': 924.0, 'floor_z': -48.0, 'ceil_z': 445.9, 'ceil_max_z': 865.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TSpawn', 'x0': -1728.0, 'x1': -896.0, 'y0': -468.0, 'y1': 860.0, 'floor_z': -64.0, 'ceil_z': 255.4, 'ceil_max_z': 399.7, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TopofMid', 'x0': 1344.0, 'x1': 1504.0, 'y0': 28.0, 'y1': 1228.0, 'floor_z': 119.7, 'ceil_z': 969.6, 'ceil_max_z': 996.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Underpass', 'x0': 224.0, 'x1': 304.0, 'y0': 44.0, 'y1': 732.0, 'floor_z': -9.2, 'ceil_z': 100.8, 'ceil_max_z': 690.6, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Upstairs', 'x0': -584.0, 'x1': -312.0, 'y0': 76.0, 'y1': 371.0, 'floor_z': 5.7, 'ceil_z': 171.9, 'ceil_max_z': 435.6, 'indoor': False, 'layer': 'upper', 'site': ''}]}, 'de_nuke': {'map_name': 'de_nuke', 'display_name': '核子危机 (Nuke)', 'cs2_client_version': 2000955, 'patch_version': '1.42.0.2', 'version_date': '2026-12-16', 'mesh_triangles_2000955': 89563, 'pos_x': -3453.0, 'pos_y': 2887.0, 'scale': 7.0, 'z_cutoff': -495.0, 'has_lower_radar': True, 'verticalsections': {'default': {'AltitudeMax': '10000', 'AltitudeMin': '-495'}, 'lower': {'AltitudeMax': '-495', 'AltitudeMin': '-10000'}}, 'solid_slab': {'z': -495.0, 'x0': -350.0, 'x1': 1750.0, 'y0': -2150.0, 'y1': 350.0, 'margin': 20.0}, 'world_bounds': (-3000.0, 3496.0, -2484.0, 928.0, -776.0, 104.0), 'zones': [{'name': 'Admin', 'x0': 1025.0, 'x1': 1224.0, 'y0': -264.0, 'y1': 152.0, 'floor_z': -416.0, 'ceil_z': -256.2, 'ceil_max_z': -256.2, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'BombsiteA', 'x0': 325.0, 'x1': 968.0, 'y0': -1448.0, 'y1': -328.0, 'floor_z': -416.0, 'ceil_z': 34.0, 'ceil_max_z': 64.1, 'indoor': False, 'layer': 'upper', 'site': 'A'}, {'name': 'BombsiteB', 'x0': 320.0, 'x1': 1016.0, 'y0': -1328.0, 'y1': -100.0, 'floor_z': -768.0, 'ceil_z': -488.2, 'ceil_max_z': -432.0, 'indoor': True, 'layer': 'lower', 'site': 'B'}, {'name': 'CTSpawn', 'x0': 2050.0, 'x1': 3496.0, 'y0': -1072.0, 'y1': -280.0, 'floor_z': -351.9, 'ceil_z': 176.0, 'ceil_max_z': 498.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Catwalk', 'x0': 1300.0, 'x1': 1350.0, 'y0': -560.0, 'y1': -304.0, 'floor_z': -239.9, 'ceil_z': 610.1, 'ceil_max_z': 610.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Control', 'x0': 64.0, 'x1': 264.0, 'y0': -248.0, 'y1': 144.0, 'floor_z': -416.0, 'ceil_z': -256.2, 'ceil_max_z': -256.2, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Crane', 'x0': 300.0, 'x1': 975.0, 'y0': -976.0, 'y1': -725.0, 'floor_z': -128.0, 'ceil_z': 63.9, 'ceil_max_z': 65.1, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Decon', 'x0': 125.0, 'x1': 288.0, 'y0': -1528.0, 'y1': -1275.0, 'floor_z': -776.0, 'ceil_z': -645.1, 'ceil_max_z': -645.1, 'indoor': True, 'layer': 'lower', 'site': ''}, {'name': 'Garage', 'x0': 1320.0, 'x1': 2024.0, 'y0': -2312.0, 'y1': -1632.0, 'floor_z': -416.0, 'ceil_z': -240.1, 'ceil_max_z': -108.1, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Heaven', 'x0': 1000.0, 'x1': 1275.0, 'y0': -475.0, 'y1': -325.0, 'floor_z': -128.0, 'ceil_z': 64.0, 'ceil_max_z': 64.0, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Hell', 'x0': 1032.0, 'x1': 1375.0, 'y0': -550.0, 'y1': -300.0, 'floor_z': -416.0, 'ceil_z': -248.1, 'ceil_max_z': -136.2, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Hut', 'x0': 280.0, 'x1': 448.0, 'y0': -1168.0, 'y1': -775.0, 'floor_z': -392.0, 'ceil_z': -264.1, 'ceil_max_z': 25.5, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'HutRoof', 'x0': 352.0, 'x1': 475.0, 'y0': -1200.0, 'y1': -904.0, 'floor_z': -255.7, 'ceil_z': 15.4, 'ceil_max_z': 65.3, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Lobby', 'x0': -475.0, 'x1': 248.0, 'y0': -1152.0, 'y1': -675.0, 'floor_z': -416.0, 'ceil_z': -204.1, 'ceil_max_z': -152.8, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'LockerRoom', 'x0': 1032.0, 'x1': 1368.0, 'y0': -775.0, 'y1': -600.0, 'floor_z': -416.0, 'ceil_z': -248.2, 'ceil_max_z': -248.1, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Mini', 'x0': 512.0, 'x1': 825.0, 'y0': -1776.0, 'y1': -1550.0, 'floor_z': -416.0, 'ceil_z': -248.1, 'ceil_max_z': -248.0, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Observation', 'x0': 1056.0, 'x1': 1416.0, 'y0': -648.0, 'y1': -375.0, 'floor_z': -640.0, 'ceil_z': -448.1, 'ceil_max_z': -448.0, 'indoor': True, 'layer': 'lower', 'site': ''}, {'name': 'Outside', 'x0': -900.0, 'x1': 2040.0, 'y0': -2484.0, 'y1': -280.0, 'floor_z': -416.0, 'ceil_z': 434.0, 'ceil_max_z': 434.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Rafters', 'x0': 288.0, 'x1': 1000.0, 'y0': -725.3, 'y1': -272.0, 'floor_z': -212.7, 'ceil_z': 150.2, 'ceil_max_z': 150.2, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Ramp', 'x0': 312.0, 'x1': 960.0, 'y0': -250.0, 'y1': 928.0, 'floor_z': -640.3, 'ceil_z': -194.0, 'ceil_max_z': 434.0, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'Roof', 'x0': -496.0, 'x1': 248.0, 'y0': -1376.0, 'y1': -275.0, 'floor_z': -172.0, 'ceil_z': 678.0, 'ceil_max_z': 754.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Secret', 'x0': 1256.0, 'x1': 1600.0, 'y0': -2456.0, 'y1': -2050.0, 'floor_z': -640.0, 'ceil_z': -448.2, 'ceil_max_z': -176.1, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'Silo', 'x0': -120.0, 'x1': 272.0, 'y0': -1848.0, 'y1': -1448.0, 'floor_z': -37.7, 'ceil_z': 812.9, 'ceil_max_z': 830.8, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Squeaky', 'x0': -240.0, 'x1': 225.0, 'y0': -1368.0, 'y1': -1200.0, 'floor_z': -416.0, 'ceil_z': -264.0, 'ceil_max_z': -264.0, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'TSpawn', 'x0': -3000.0, 'x1': -928.0, 'y0': -1368.0, 'y1': -584.0, 'floor_z': -423.9, 'ceil_z': -44.1, 'ceil_max_z': 434.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Trophy', 'x0': -0.0, 'x1': 248.0, 'y0': -640.0, 'y1': -300.0, 'floor_z': -416.0, 'ceil_z': -256.2, 'ceil_max_z': -256.2, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Tunnels', 'x0': 32.0, 'x1': 1672.0, 'y0': -2000.0, 'y1': -880.0, 'floor_z': -768.0, 'ceil_z': -608.0, 'ceil_max_z': -448.1, 'indoor': True, 'layer': 'lower', 'site': ''}, {'name': 'Vending', 'x0': -216.0, 'x1': -32.0, 'y0': -650.0, 'y1': -352.0, 'floor_z': -416.0, 'ceil_z': -256.2, 'ceil_max_z': -256.2, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Vents', 'x0': 425.0, 'x1': 1008.0, 'y0': -1504.0, 'y1': -1352.0, 'floor_z': -647.9, 'ceil_z': -423.4, 'ceil_max_z': -421.7, 'indoor': True, 'layer': 'lower', 'site': ''}]}, 'de_ancient': {'map_name': 'de_ancient', 'display_name': '远古遗迹 (Ancient)', 'cs2_client_version': 2000955, 'patch_version': '1.42.0.2', 'version_date': '2026-12-16', 'mesh_triangles_2000955': 455880, 'pos_x': -2953.0, 'pos_y': 2164.0, 'scale': 5.0, 'z_cutoff': None, 'has_lower_radar': False, 'verticalsections': None, 'solid_slab': None, 'world_bounds': (-2264.0, 1400.0, -2528.0, 1820.0, -192.0, 312.0), 'zones': [{'name': 'Alley', 'x0': -64.0, 'x1': 1400.0, 'y0': 408.0, 'y1': 984.0, 'floor_z': 54.6, 'ceil_z': 564.5, 'ceil_max_z': 969.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'BombsiteA', 'x0': -2144.0, 'x1': -875.0, 'y0': 336.0, 'y1': 1224.0, 'floor_z': 52.1, 'ceil_z': 901.8, 'ceil_max_z': 910.2, 'indoor': False, 'layer': 'upper', 'site': 'A'}, {'name': 'BombsiteB', 'x0': 640.0, 'x1': 1400.0, 'y0': -344.0, 'y1': 736.0, 'floor_z': 122.7, 'ceil_z': 969.2, 'ceil_max_z': 980.7, 'indoor': False, 'layer': 'upper', 'site': 'B'}, {'name': 'CTSpawn', 'x0': -864.0, 'x1': -80.0, 'y0': 984.0, 'y1': 1820.0, 'floor_z': 23.8, 'ceil_z': 874.9, 'ceil_max_z': 910.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'House', 'x0': -688.0, 'x1': -80.0, 'y0': 312.0, 'y1': 920.0, 'floor_z': 77.7, 'ceil_z': 323.6, 'ceil_max_z': 382.0, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'MainHall', 'x0': -2264.0, 'x1': -1680.0, 'y0': -688.0, 'y1': 312.0, 'floor_z': 72.0, 'ceil_z': 234.6, 'ceil_max_z': 283.1, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Middle', 'x0': -1056.0, 'x1': -136.0, 'y0': -875.0, 'y1': -8.0, 'floor_z': 32.1, 'ceil_z': 882.7, 'ceil_max_z': 935.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Outside', 'x0': -2150.0, 'x1': -824.0, 'y0': -1800.0, 'y1': -736.0, 'floor_z': -120.0, 'ceil_z': 200.0, 'ceil_max_z': 200.0, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Ramp', 'x0': 1176.0, 'x1': 1375.0, 'y0': -875.0, 'y1': -232.0, 'floor_z': 2.5, 'ceil_z': 852.6, 'ceil_max_z': 891.7, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Ruins', 'x0': 504.0, 'x1': 1248.0, 'y0': -1625.0, 'y1': -1048.0, 'floor_z': -54.8, 'ceil_z': 797.0, 'ceil_max_z': 817.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'SideEntrance', 'x0': 50.0, 'x1': 568.1, 'y0': -632.0, 'y1': 296.0, 'floor_z': 152.7, 'ceil_z': 364.4, 'ceil_max_z': 485.6, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'SideHall', 'x0': -1624.0, 'x1': -984.0, 'y0': -384.0, 'y1': 475.0, 'floor_z': 90.1, 'ceil_z': 302.1, 'ceil_max_z': 353.4, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'TSideLower', 'x0': 608.0, 'x1': 1168.0, 'y0': -880.0, 'y1': -480.0, 'floor_z': 6.3, 'ceil_z': 857.3, 'ceil_max_z': 866.7, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TSideUpper', 'x0': -248.0, 'x1': 600.0, 'y0': -904.0, 'y1': -675.0, 'floor_z': 117.0, 'ceil_z': 967.8, 'ceil_max_z': 1010.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TSpawn', 'x0': -800.0, 'x1': -224.0, 'y0': -2528.0, 'y1': -1536.0, 'floor_z': -170.5, 'ceil_z': 678.4, 'ceil_max_z': 686.7, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TopofMid', 'x0': -625.0, 'x1': -400.0, 'y0': -0.0, 'y1': 248.0, 'floor_z': 109.0, 'ceil_z': 959.0, 'ceil_max_z': 1003.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Tunnel', 'x0': -192.0, 'x1': 456.0, 'y0': -1900.0, 'y1': -1800.0, 'floor_z': -167.9, 'ceil_z': -40.1, 'ceil_max_z': -40.1, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Water', 'x0': 480.0, 'x1': 784.0, 'y0': -2200.0, 'y1': -1640.0, 'floor_z': -173.0, 'ceil_z': 678.0, 'ceil_max_z': 683.7, 'indoor': False, 'layer': 'upper', 'site': ''}]}, 'de_anubis': {'map_name': 'de_anubis', 'display_name': '阿努比斯 (Anubis)', 'cs2_client_version': 2000955, 'patch_version': '1.42.0.2', 'version_date': '2026-12-16', 'mesh_triangles_2000955': 378619, 'pos_x': -2796.0, 'pos_y': 3328.0, 'scale': 5.22, 'z_cutoff': None, 'has_lower_radar': False, 'verticalsections': None, 'solid_slab': None, 'world_bounds': (-2032.0, 1984.0, -1872.0, 3200.0, -256.0, 224.0), 'zones': [{'name': 'Alley', 'x0': -1344.0, 'x1': -1120.0, 'y0': 992.0, 'y1': 1584.0, 'floor_z': -35.0, 'ceil_z': 815.0, 'ceil_max_z': 824.4, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'BackofB', 'x0': -816.0, 'x1': -560.0, 'y0': 480.0, 'y1': 976.0, 'floor_z': 34.8, 'ceil_z': 270.8, 'ceil_max_z': 886.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'BombsiteA', 'x0': 880.0, 'x1': 1560.0, 'y0': 1408.0, 'y1': 2320.0, 'floor_z': -192.0, 'ceil_z': 296.0, 'ceil_max_z': 698.0, 'indoor': False, 'layer': 'upper', 'site': 'A'}, {'name': 'BombsiteB', 'x0': -1632.0, 'x1': -864.0, 'y0': 224.0, 'y1': 976.0, 'floor_z': -7.0, 'ceil_z': 812.4, 'ceil_max_z': 850.1, 'indoor': False, 'layer': 'upper', 'site': 'B'}, {'name': 'Bricks', 'x0': -1024.0, 'x1': -848.0, 'y0': 992.0, 'y1': 1216.0, 'floor_z': 32.0, 'ceil_z': 259.9, 'ceil_max_z': 882.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Bridge', 'x0': -512.0, 'x1': 96.0, 'y0': -480.0, 'y1': 592.0, 'floor_z': 0.2, 'ceil_z': 850.2, 'ceil_max_z': 850.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'CTSideUpper', 'x0': -928.0, 'x1': -96.0, 'y0': 1888.0, 'y1': 2384.0, 'floor_z': -176.0, 'ceil_z': 24.0, 'ceil_max_z': 866.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'CTSpawn', 'x0': -1040.0, 'x1': 400.0, 'y0': 2304.0, 'y1': 2800.0, 'floor_z': -176.0, 'ceil_z': -32.0, 'ceil_max_z': 722.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Canal', 'x0': -480.0, 'x1': 1264.0, 'y0': -0.0, 'y1': 960.0, 'floor_z': -188.8, 'ceil_z': 661.2, 'ceil_max_z': 698.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Connector', 'x0': -800.0, 'x1': -592.0, 'y0': 48.0, 'y1': 432.0, 'floor_z': -95.9, 'ceil_z': 709.0, 'ceil_max_z': 742.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Fountain', 'x0': 1568.0, 'x1': 1840.0, 'y0': 1664.0, 'y1': 2128.0, 'floor_z': -208.0, 'ceil_z': -84.0, 'ceil_max_z': 351.9, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Heaven', 'x0': 720.0, 'x1': 1072.0, 'y0': 1696.0, 'y1': 2400.0, 'floor_z': -208.0, 'ceil_z': -40.1, 'ceil_max_z': 604.3, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'LowerTunnel', 'x0': -1040.0, 'x1': -624.0, 'y0': 1440.0, 'y1': 1856.0, 'floor_z': -35.0, 'ceil_z': 148.6, 'ceil_max_z': 176.0, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Main', 'x0': 1360.0, 'x1': 1984.0, 'y0': 752.0, 'y1': 1648.0, 'floor_z': -152.0, 'ceil_z': 94.5, 'ceil_max_z': 698.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'MidDoors', 'x0': 64.0, 'x1': 400.0, 'y0': 400.0, 'y1': 720.0, 'floor_z': -33.9, 'ceil_z': 816.1, 'ceil_max_z': 818.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Middle', 'x0': -176.0, 'x1': 400.0, 'y0': 688.0, 'y1': 1648.0, 'floor_z': -32.0, 'ceil_z': 201.4, 'ceil_max_z': 818.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'OutsideLong', 'x0': -2032.0, 'x1': -912.0, 'y0': -528.0, 'y1': 480.0, 'floor_z': -125.0, 'ceil_z': -15.0, 'ceil_max_z': 742.5, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'PalaceInterior', 'x0': -816.0, 'x1': 32.0, 'y0': 992.0, 'y1': 1872.0, 'floor_z': 8.3, 'ceil_z': 239.8, 'ceil_max_z': 392.3, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Ruins', 'x0': -1504.0, 'x1': -528.0, 'y0': -1344.0, 'y1': -192.0, 'floor_z': 64.0, 'ceil_z': 914.0, 'ceil_max_z': 946.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'SnipersNest', 'x0': -1312.0, 'x1': -944.0, 'y0': 1600.0, 'y1': 2048.0, 'floor_z': 48.0, 'ceil_z': 898.0, 'ceil_max_z': 898.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Street', 'x0': 112.0, 'x1': 1536.0, 'y0': -960.0, 'y1': -256.0, 'floor_z': -32.0, 'ceil_z': 818.0, 'ceil_max_z': 849.0, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TSideUpper', 'x0': 1280.0, 'x1': 1536.0, 'y0': -240.0, 'y1': 608.0, 'floor_z': 0.1, 'ceil_z': 838.0, 'ceil_max_z': 850.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TSpawn', 'x0': -864.0, 'x1': 800.0, 'y0': -1872.0, 'y1': -976.0, 'floor_z': -13.6, 'ceil_z': 838.0, 'ceil_max_z': 851.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'TStairs', 'x0': 720.0, 'x1': 912.0, 'y0': -320.0, 'y1': -16.0, 'floor_z': -192.0, 'ceil_z': -82.0, 'ceil_max_z': 730.1, 'indoor': False, 'layer': 'upper', 'site': ''}, {'name': 'Tunnel', 'x0': 192.0, 'x1': 464.0, 'y0': 1968.0, 'y1': 2496.0, 'floor_z': -168.0, 'ceil_z': 73.0, 'ceil_max_z': 159.9, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'TunnelStairs', 'x0': 192.0, 'x1': 672.0, 'y0': 1760.0, 'y1': 2096.0, 'floor_z': -168.0, 'ceil_z': -40.1, 'ceil_max_z': 160.0, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Walkway', 'x0': 720.0, 'x1': 1072.0, 'y0': 1216.0, 'y1': 1680.0, 'floor_z': -208.0, 'ceil_z': -88.1, 'ceil_max_z': -30.5, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'Water', 'x0': -880.0, 'x1': 544.0, 'y0': 2816.0, 'y1': 3200.0, 'floor_z': -150.0, 'ceil_z': 700.0, 'ceil_max_z': 700.0, 'indoor': False, 'layer': 'upper', 'site': ''}]}, 'de_train': {'map_name': 'de_train', 'display_name': '列车停放站 (Train · CS2 Remake)', 'cs2_client_version': 2000955, 'patch_version': '1.42.0.2', 'version_date': '2026-12-16', 'mesh_triangles_2000955': 428865, 'pos_x': -2308.0, 'pos_y': 2078.0, 'scale': 4.082077, 'z_cutoff': -50.0, 'has_lower_radar': True, 'verticalsections': {'default': {'AltitudeMax': '20000', 'AltitudeMin': '-50'}, 'lower': {'AltitudeMax': '-50', 'AltitudeMin': '-5000'}}, 'solid_slab': None, 'world_bounds': (-2240.0, 1792.0, -1808.0, 1776.0, -352.0, 128.0), 'zones': [{'name': 'Alley', 'x0': -320.0, 'x1': 608.0, 'y0': 1232.0, 'y1': 1776.0, 'floor_z': -216.1, 'ceil_z': 633.1, 'ceil_max_z': 634.0, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'BackofB', 'x0': -1152.0, 'x1': -560.0, 'y0': -1776.0, 'y1': -512.0, 'floor_z': -320.0, 'ceil_z': 24.0, 'ceil_max_z': 24.0, 'indoor': True, 'layer': 'lower', 'site': ''}, {'name': 'BombsiteA', 'x0': -480.0, 'x1': 688.0, 'y0': -288.0, 'y1': 672.0, 'floor_z': -217.6, 'ceil_z': 631.0, 'ceil_max_z': 634.0, 'indoor': False, 'layer': 'lower', 'site': 'A'}, {'name': 'BombsiteB', 'x0': -500.0, 'x1': 1072.0, 'y0': -1808.0, 'y1': -800.0, 'floor_z': -350.9, 'ceil_z': 499.1, 'ceil_max_z': 506.4, 'indoor': False, 'layer': 'lower', 'site': 'B'}, {'name': 'CTSpawn', 'x0': 1216.0, 'x1': 1792.0, 'y0': -1616.0, 'y1': -576.0, 'floor_z': -328.0, 'ceil_z': 522.2, 'ceil_max_z': 546.0, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'Connector', 'x0': 128.0, 'x1': 768.0, 'y0': -736.0, 'y1': -296.0, 'floor_z': -217.0, 'ceil_z': -3.1, 'ceil_max_z': 634.0, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'Dumpster', 'x0': -575.0, 'x1': -324.0, 'y0': 1276.0, 'y1': 1600.0, 'floor_z': -216.3, 'ceil_z': 633.6, 'ceil_max_z': 637.0, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'ElectricalBox', 'x0': -275.0, 'x1': -74.0, 'y0': -100.0, 'y1': 150.0, 'floor_z': -216.0, 'ceil_z': 634.0, 'ceil_max_z': 634.0, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'Entrance', 'x0': 1104.0, 'x1': 1792.0, 'y0': -1792.0, 'y1': -825.0, 'floor_z': -321.7, 'ceil_z': -100.0, 'ceil_max_z': -84.0, 'indoor': True, 'layer': 'lower', 'site': ''}, {'name': 'Ivy', 'x0': 720.0, 'x1': 1288.0, 'y0': 640.0, 'y1': 1760.0, 'floor_z': -216.0, 'ceil_z': 23.7, 'ceil_max_z': 634.0, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'LongDog', 'x0': -1326.0, 'x1': -322.0, 'y0': -610.0, 'y1': -176.0, 'floor_z': -215.5, 'ceil_z': -23.2, 'ceil_max_z': 98.2, 'indoor': True, 'layer': 'lower', 'site': ''}, {'name': 'TMain', 'x0': -976.0, 'x1': -544.0, 'y0': 248.0, 'y1': 1248.0, 'floor_z': -216.0, 'ceil_z': -9.8, 'ceil_max_z': 634.0, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'TSideUpper', 'x0': -1024.0, 'x1': -560.0, 'y0': -464.0, 'y1': 936.0, 'floor_z': -1.0, 'ceil_z': 174.9, 'ceil_max_z': 282.9, 'indoor': True, 'layer': 'upper', 'site': ''}, {'name': 'TSpawn', 'x0': -2240.0, 'x1': -584.0, 'y0': 1088.0, 'y1': 1504.0, 'floor_z': -216.0, 'ceil_z': 3.9, 'ceil_max_z': 634.0, 'indoor': False, 'layer': 'lower', 'site': ''}, {'name': 'TStairs', 'x0': -1016.0, 'x1': -856.0, 'y0': 856.0, 'y1': 1216.0, 'floor_z': -216.0, 'ceil_z': -20.4, 'ceil_max_z': -18.0, 'indoor': True, 'layer': 'lower', 'site': ''}, {'name': 'Tunnels', 'x0': 800.0, 'x1': 1712.0, 'y0': -480.5, 'y1': 600.0, 'floor_z': -222.0, 'ceil_z': 10.1, 'ceil_max_z': 224.8, 'indoor': False, 'layer': 'lower', 'site': ''}]}}


def normalize_map_name(map_name: str | None) -> str:
    return str(map_name or "").strip().lower()


def get_map_profile(map_name: str | None) -> dict[str, Any] | None:
    return MAP_PROFILES.get(normalize_map_name(map_name))


def world_to_radar_px(
    x: float,
    y: float,
    profile: dict[str, Any],
    size: int = 1024,
) -> tuple[float, float]:
    """Convert CS2 world (x, y) to radar pixel (px, py) on a 1024x1024 canvas."""
    scale = float(profile.get("scale", 5.0)) or 5.0
    pos_x = float(profile.get("pos_x", 0.0))
    pos_y = float(profile.get("pos_y", 0.0))
    ratio = float(size) / 1024.0
    px = ((float(x) - pos_x) / scale) * ratio
    py = ((pos_y - float(y)) / scale) * ratio
    return px, py


def zone_at(map_name: str | None, point) -> dict[str, Any] | None:
    """Return the best-matching 3D callout zone envelope containing or nearest to `point`."""
    prof = get_map_profile(map_name)
    if prof is None:
        return None
    px, py, pz = float(point[0]), float(point[1]), float(point[2])
    zones = prof.get("zones") or []
    slab = prof.get("solid_slab")
    if slab is not None:
        in_slab_xy = (
            float(slab["x0"]) <= px <= float(slab["x1"])
            and float(slab["y0"]) <= py <= float(slab["y1"])
        )
        if in_slab_xy:
            want_lower = pz < float(slab["z"])
            same_side = [z for z in zones if (z.get("layer") == "lower") == want_lower]
            if same_side:
                zones = same_side
    xy_hits: list[tuple[float, dict[str, Any]]] = []
    for z in zones:
        if z["x0"] - 48.0 <= px <= z["x1"] + 48.0 and z["y0"] - 48.0 <= py <= z["y1"] + 48.0:
            z_lo = float(z["floor_z"])
            z_hi = float(z["ceil_max_z"])
            if z_lo - 40.0 <= pz <= z_hi + 40.0:
                z_pen = 0.0
            else:
                z_pen = min(abs(pz - z_lo), abs(pz - z_hi))
            # Prefer tighter Z match and smaller area when zones overlap
            area = max(1.0, (z["x1"] - z["x0"]) * (z["y1"] - z["y0"]))
            xy_hits.append((z_pen * 100.0 + area * 1e-6, z))
    if xy_hits:
        xy_hits.sort(key=lambda item: item[0])
        return xy_hits[0][1]

    # Fallback: nearest zone in 3D weighted distance (favoring matching Z layer)
    best_z = None
    best_d = 1e18
    for z in zones:
        cx = 0.5 * (z["x0"] + z["x1"])
        cy = 0.5 * (z["y0"] + z["y1"])
        cz = 0.5 * (float(z["floor_z"]) + min(float(z["ceil_z"]), float(z["floor_z"]) + 240.0))
        d = ((px - cx) ** 2 + (py - cy) ** 2 + 4.0 * (pz - cz) ** 2) ** 0.5
        if d < best_d:
            best_d = d
            best_z = z
    return best_z


def same_slab_layer(map_name: str | None, point_a, point_b) -> bool:
    """Return False if two 3D points sit on opposite sides of a solid multi-level slab (e.g. de_nuke)."""
    prof = get_map_profile(map_name)
    if prof is None:
        return True
    slab = prof.get("solid_slab")
    if not slab:
        return True
    z_cut = float(slab["z"])
    x0, x1 = float(slab["x0"]), float(slab["x1"])
    y0, y1 = float(slab["y0"]), float(slab["y1"])
    ax, ay, az = float(point_a[0]), float(point_a[1]), float(point_a[2])
    bx, by, bz = float(point_b[0]), float(point_b[1]), float(point_b[2])
    a_in = (x0 <= ax <= x1) and (y0 <= ay <= y1)
    b_in = (x0 <= bx <= x1) and (y0 <= by <= y1)
    if not (a_in or b_in):
        return True
    return (az < z_cut) == (bz < z_cut)


def safe_z_bounds(
    map_name: str | None,
    point,
    subject_z: float | None = None,
) -> tuple[float, float]:
    """Return safe `(z_min, z_max)` camera elevation bounds for a map position in NoMesh mode."""
    prof = get_map_profile(map_name)
    if prof is None:
        base = float(subject_z) if subject_z is not None else float(point[2])
        return base - 40.0, base + 360.0
    ref_z = float(subject_z) if subject_z is not None else float(point[2])
    z_info = zone_at(map_name, (float(point[0]), float(point[1]), ref_z))
    wb = prof["world_bounds"]
    if z_info is not None:
        fl = float(z_info["floor_z"])
        cl = float(z_info["ceil_z"]) if z_info.get("indoor") else float(z_info["ceil_max_z"])
        z_min = fl + 24.0
        # Keep indoor cameras safely 28u below measured roof; outdoor capped at +460u above floor
        z_max = (cl - 28.0) if z_info.get("indoor") else min(cl - 32.0, fl + 480.0)
    else:
        z_min = float(wb[4]) + 24.0
        z_max = float(wb[5]) + 320.0

    # Hard slab guard for multi-level maps like de_nuke
    slab = prof.get("solid_slab")
    if slab is not None:
        px, py = float(point[0]), float(point[1])
        if float(slab["x0"]) <= px <= float(slab["x1"]) and float(slab["y0"]) <= py <= float(slab["y1"]):
            z_cut = float(slab["z"])
            margin = float(slab.get("margin", 20.0))
            if ref_z < z_cut:
                z_max = min(z_max, z_cut - margin)
                z_min = min(z_min, z_max - 48.0)
            else:
                z_min = max(z_min, z_cut + margin)
                z_max = max(z_max, z_min + 48.0)

    if z_max < z_min + 24.0:
        z_max = z_min + 24.0
    return float(z_min), float(z_max)


def clamp_camera_pos(map_name: str | None, cam, subject=None) -> np.ndarray:
    """Clamp a 3D camera coordinate safely inside a map's NoMesh spatial envelope."""
    pt = np.asarray(cam, dtype=float).reshape(3).copy()
    prof = get_map_profile(map_name)
    if prof is None:
        return pt
    wb = prof["world_bounds"]
    margin_xy = 180.0
    pt[0] = float(np.clip(pt[0], float(wb[0]) - margin_xy, float(wb[1]) + margin_xy))
    pt[1] = float(np.clip(pt[1], float(wb[2]) - margin_xy, float(wb[3]) + margin_xy))
    subj_z = float(subject[2]) if subject is not None else float(pt[2])
    z_lo, z_hi = safe_z_bounds(map_name, pt, subject_z=subj_z)
    pt[2] = float(np.clip(pt[2], z_lo, z_hi))
    return pt


def envelope_clear_many(map_name: str | None, cams, targets=None) -> np.ndarray:
    """Return boolean array indicating which camera points stay inside the map's NoMesh envelope."""
    arr = np.asarray(cams, dtype=float)
    if arr.ndim == 1:
        arr = arr.reshape(1, 3)
    n = len(arr)
    if n == 0:
        return np.ones(0, dtype=bool)
    prof = get_map_profile(map_name)
    if prof is None:
        return np.ones(n, dtype=bool)
    tgt_arr = None
    if targets is not None:
        tgt_arr = np.asarray(targets, dtype=float)
        if tgt_arr.ndim == 1:
            tgt_arr = np.repeat(tgt_arr.reshape(1, 3), n, axis=0)
    wb = prof["world_bounds"]
    margin_xy = 220.0
    out = np.ones(n, dtype=bool)
    for i in range(n):
        c = arr[i]
        if not (
            float(wb[0]) - margin_xy <= c[0] <= float(wb[1]) + margin_xy
            and float(wb[2]) - margin_xy <= c[1] <= float(wb[3]) + margin_xy
        ):
            out[i] = False
            continue
        subj_z = float(tgt_arr[i, 2]) if tgt_arr is not None else float(c[2])
        if tgt_arr is not None and not same_slab_layer(map_name, c, tgt_arr[i]):
            out[i] = False
            continue
        z_lo, z_hi = safe_z_bounds(map_name, c, subject_z=subj_z)
        # Allow a gentle 18u tolerance above/below envelope edge when checking existing curves
        if c[2] < z_lo - 18.0 or c[2] > z_hi + 18.0:
            out[i] = False
    return out


def render_nomesh_radar_png(
    map_name: str,
    out_path: Path | str,
    layer: str = "default",
    size: int = 1024,
) -> Path | None:
    """Render an offline tactical vector radar PNG aligned to official CS2 map coordinates.

    Used seamlessly as the NoMesh fallback whenever official awpy-data radar PNGs are
    unavailable, so Director Studio UI radar previews work 100% offline on all 7 maps.
    """
    prof = get_map_profile(map_name)
    if prof is None:
        return None
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None

    img = Image.new("RGBA", (size, size), (15, 17, 21, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle tactical coordinate grid
    step = max(32, size // 16)
    for g in range(step, size, step):
        col = (34, 38, 46, 150) if (g // step) % 4 == 0 else (24, 27, 34, 110)
        draw.line([(g, 0), (g, size)], fill=col, width=1)
        draw.line([(0, g), (size, g)], fill=col, width=1)

    zones = prof.get("zones") or []
    z_cut = prof.get("z_cutoff")
    for z in zones:
        if layer == "lower" and z_cut is not None and z.get("layer") != "lower":
            continue
        x0, y0 = world_to_radar_px(z["x0"], z["y1"], prof, size=size)
        x1, y1 = world_to_radar_px(z["x1"], z["y0"], prof, size=size)
        rx0, rx1 = min(x0, x1), max(x0, x1)
        ry0, ry1 = min(y0, y1), max(y0, y1)
        site = z.get("site", "")
        indoor = bool(z.get("indoor"))
        is_lower = z.get("layer") == "lower"
        if site == "A":
            fill = (212, 146, 48, 92)
            outline = (232, 172, 74, 235)
        elif site == "B":
            fill = (68, 162, 188, 92)
            outline = (98, 198, 224, 235)
        elif is_lower and layer != "lower":
            fill = (48, 56, 74, 64)
            outline = (90, 108, 138, 155)
        elif indoor:
            fill = (54, 58, 66, 115)
            outline = (112, 120, 134, 190)
        else:
            fill = (42, 46, 52, 95)
            outline = (94, 102, 114, 175)
        draw.rectangle([rx0, ry0, rx1, ry1], fill=fill, outline=outline, width=2)
        cx, cy = 0.5 * (rx0 + rx1), 0.5 * (ry0 + ry1)
        label = z["name"]
        if site in ("A", "B"):
            draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=outline, outline=(18, 20, 24, 255), width=2)
            draw.text((cx - 4, cy - 6), site, fill=(14, 16, 20, 255))
            draw.text((rx0 + 6, ry0 + 6), label, fill=(235, 238, 244, 215))
        elif (rx1 - rx0) >= 48 and (ry1 - ry0) >= 26:
            draw.text((rx0 + 5, ry0 + 4), label[:14], fill=(176, 184, 196, 195))

    # Header & legend bar
    draw.rectangle([14, 14, min(size - 14, 540), 58], fill=(18, 20, 26, 220), outline=(74, 82, 96, 220), width=1)
    layer_tag = f" · {layer.upper()}" if z_cut is not None else ""
    draw.text(
        (24, 22),
        f"{prof['map_name'].upper()}{layer_tag}  |  NoMesh Tactical Radar (CS2 {MAP_DATA_PATCH_VERSION} / {MAP_DATA_CLIENT_VERSION})",
        fill=(226, 230, 236, 240),
    )
    draw.text(
        (24, 39),
        f"pos=({prof['pos_x']:.0f}, {prof['pos_y']:.0f}) scale={prof['scale']}  z_cutoff={z_cut}",
        fill=(158, 166, 178, 220),
    )
    img.convert("RGB").save(out, format="PNG")
    return out
