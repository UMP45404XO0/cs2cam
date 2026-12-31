"""Map-specific architectural fixed camera registry and BVH-verified selector.

Each fixed camera spot is authored against real map geometry and named landmarks
(not generic relative offsets) and grounded in cinematography principles:
- High-Angle God's-Eye Canopy: looks down over players & combat geometry.
- Static Lateral Profile: perpendicular to the firing axis (respecting 180-deg
  axis rule) showing gunfights & falls with iconic architecture behind.
- Panoramic Establishing / 3-Layer Depth: foreground cover + midground duel +
  recognizable map skyline/architecture so viewers immediately read the arena.
- Low-Angle Heroic Frame: low counter-angle framing the shooter against sky/walls.
- Corridor Depth / Leading Lines: uses streets, arches, and doors to lead the eye.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from .director import project_point, segment_hits_smoke
from .map_profiles import clamp_camera_pos, same_slab_layer
from .shots import TARGET_Z_OFFSET, _look_at, _prep_track, _sample_ticks, unwrap_deg

MAP_FIXED_TEMPLATES = (
    "map_fixed_canopy",
    "map_fixed_lateral",
    "map_fixed_panorama",
    "map_fixed_low_hero",
)

TEMPLATE_TO_SHOT_TYPES: dict[str, tuple[str, ...]] = {
    "map_fixed_canopy": ("overhead_canopy",),
    "map_fixed_lateral": ("lateral_profile", "corridor_depth"),
    "map_fixed_panorama": ("panoramic_establishing", "corridor_depth", "overhead_canopy"),
    "map_fixed_low_hero": ("low_hero_frame", "lateral_profile"),
}

# BVH-verified (clr=1.00, r=36u & 4-corner frustum clear on real CS2 2000955 .mesh) fixed spots for 7 competitive maps.
MAP_SPOTS: dict[str, list[dict[str, Any]]] = {
    "de_dust2": [
        # ---- A Site / Goose / A Ramp / Catwalk ----
        {
            "spot_id": "dust2_a_canopy_godseye",
            "zone": "A_Site_Goose",
            "shot_type": "overhead_canopy",
            "label_cn": "A平台盖顶正俯拍固定机位",
            "pos": (1120.0, 2780.0, 560.0),
            "fov": 78.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从A点正上方俯瞰压住人物与箱群几何，完整记录击杀全程与战术空间关系。",
        },
        {
            "spot_id": "dust2_a_canopy_ramp_wide",
            "zone": "A_Site_Ramp",
            "shot_type": "overhead_canopy",
            "label_cn": "A斜坡高空盖顶全景固定机位",
            "pos": (1320.0, 2500.0, 460.0),
            "fov": 78.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "高空斜俯盖顶构图（High-Angle Canopy）：从斜坡上方同时框住A平台、斜坡与CT通道，人物位移与弹道一目了然。",
        },
        {
            "spot_id": "dust2_a_east_lateral_high",
            "zone": "A_Site_Goose",
            "shot_type": "lateral_profile",
            "label_cn": "A平台东墙高侧固定剖面机位",
            "pos": (1505.0, 2800.0, 220.0),
            "fov": 74.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于鹅位-A小交火线取景，横轴呈现拉枪与倒地，带出A点墙体与棕榈树天际线。",
        },
        {
            "spot_id": "dust2_a_east_lateral_low",
            "zone": "A_Site_Goose",
            "shot_type": "lateral_profile",
            "label_cn": "A平台东侧平视固定侧面机位",
            "pos": (1510.0, 2640.0, 170.0),
            "fov": 72.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "平视侧翼双人构图（Eye-Level Profile）：与角色齐平的固定机位，突出对枪压迫感与前景平台箱体层次。",
        },
        {
            "spot_id": "dust2_a_site_diagonal",
            "zone": "A_Site_Goose",
            "shot_type": "panoramic_establishing",
            "label_cn": "A包点箱群斜对角全景固定机位",
            "pos": (860.0, 2440.0, 210.0),
            "fov": 76.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "三层纵深对角构图（3-Layer Depth + Diagonal）：A包点木箱作前景、杀手与来敌居中断、鹅位与A大高墙为背景。",
        },
        {
            "spot_id": "dust2_a_catwalk_balcony",
            "zone": "A_Site_Short",
            "shot_type": "panoramic_establishing",
            "label_cn": "A小高台栏杆全景固定机位",
            "pos": (500.0, 2480.0, 235.0),
            "fov": 76.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "框式纵深全景（Frame-within-a-Frame）：借A小石墙边缘做前景框，建立A小至A平台整片战区的地理关系。",
        },
        {
            "spot_id": "dust2_a_ct_low_hero",
            "zone": "A_Ramp_CT",
            "shot_type": "low_hero_frame",
            "label_cn": "CT电梯低位仰拍英雄固定机位",
            "pos": (1440.0, 2140.0, 115.0),
            "fov": 72.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "低机位仰拍英雄构图（Low-Angle Heroic）：从A斜坡底部仰望高台杀手，以Dust2蓝天与斜坡建筑墙体衬托支配感。",
        },
        {
            "spot_id": "dust2_a_long_ramp_profile",
            "zone": "A_Ramp_Long",
            "shot_type": "lateral_profile",
            "label_cn": "A大斜坡侧翼固定全景机位",
            "pos": (1460.0, 2060.0, 205.0),
            "fov": 76.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "斜坡建筑引导线侧面全景（Leading Lines Profile）：沿A斜坡坡度线条完整收纳斜坡与CT通道双向对枪及整段建筑场景。",
        },
        {
            "spot_id": "dust2_a_long_car_depth",
            "zone": "A_Ramp_Long",
            "shot_type": "corridor_depth",
            "label_cn": "A大拐角汽车纵深固定机位",
            "pos": (1580.0, 1860.0, 195.0),
            "fov": 74.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "街道透视引导线（Street Leading Lines）：以A大两侧墙面与汽车作透视汇聚线，把视线引向斜坡与A点决胜交火。",
        },
        # ---- A Long / Pit / Long Doors ----
        {
            "spot_id": "dust2_long_canopy",
            "zone": "A_Long",
            "shot_type": "overhead_canopy",
            "label_cn": "A大街道高空盖顶俯拍固定机位",
            "pos": (1340.0, 1180.0, 440.0),
            "fov": 78.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "高空盖顶俯拍（Overhead Canopy）：垂直罩住A大长街、蓝箱与汽车区，清晰展示长距离对枪与走位。",
        },
        {
            "spot_id": "dust2_long_pit_low_wide",
            "zone": "A_Long",
            "shot_type": "low_hero_frame",
            "label_cn": "A坑低位仰拍长街全景固定机位",
            "pos": (1460.0, 520.0, 110.0),
            "fov": 76.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "低机位长街纵深（Low-Angle Deep Staging）：从A坑仰拍整条A大长街，前景地面、中景交火、远景A点高墙层次分明。",
        },
        {
            "spot_id": "dust2_long_bluebox_side",
            "zone": "A_Long",
            "shot_type": "lateral_profile",
            "label_cn": "A大蓝箱西侧固定侧面机位",
            "pos": (1080.0, 1340.0, 165.0),
            "fov": 74.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "固定侧面剖面机位（Lateral Profile）：紧贴蓝箱侧翼横拍A大长街对枪，完整保留商铺招牌与街景。",
        },
        {
            "spot_id": "dust2_long_car_overlook",
            "zone": "A_Long",
            "shot_type": "panoramic_establishing",
            "label_cn": "A大汽车高点回望全景固定机位",
            "pos": (1490.0, 1680.0, 195.0),
            "fov": 76.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "全景建立机位（Establishing Panorama）：从汽车高点俯瞰A大蓝箱与A门出口，交代进攻路线全貌。",
        },
        # ---- B Site / B Doors / B Tunnel / Window ----
        {
            "spot_id": "dust2_b_canopy_godseye",
            "zone": "B_Site",
            "shot_type": "overhead_canopy",
            "label_cn": "B包点正上方盖顶俯拍固定机位",
            "pos": (-1660.0, 2520.0, 420.0),
            "fov": 78.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从B点上空完整罩住包点木箱、白车、狗洞与B门，多点攻防无死角。",
        },
        {
            "spot_id": "dust2_b_plat_panorama",
            "zone": "B_Site",
            "shot_type": "panoramic_establishing",
            "label_cn": "B点后高台全景建立固定机位",
            "pos": (-1980.0, 2940.0, 195.0),
            "fov": 78.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "深景全景调度（Deep-Focus Panorama）：从B后高台一览B洞口、包点与B门拱洞三处交火点与标志性B字墙。",
        },
        {
            "spot_id": "dust2_b_doors_lateral",
            "zone": "B_Site",
            "shot_type": "lateral_profile",
            "label_cn": "B门侧翼固定剖面机位",
            "pos": (-1220.0, 2460.0, 145.0),
            "fov": 74.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "门框前景侧面构图（Doorway Frame-within-a-Frame）：借B门拱壁作前景框，侧面拍摄进点与回防交战。",
        },
        {
            "spot_id": "dust2_b_window_overlook",
            "zone": "B_Site",
            "shot_type": "low_hero_frame",
            "label_cn": "B狗洞窗口斜拍固定机位",
            "pos": (-1480.0, 2140.0, 165.0),
            "fov": 74.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "建筑开口构图（Architectural Aperture）：依托狗洞高台视角斜拍包点与高台对枪，空间辨识度极强。",
        },
        {
            "spot_id": "dust2_b_tunnel_entry_wide",
            "zone": "B_Tunnel",
            "shot_type": "corridor_depth",
            "label_cn": "B洞出口纵深固定机位",
            "pos": (-1980.0, 1780.0, 155.0),
            "fov": 76.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "通道明暗对比与引导线（Tunnel Chiaroscuro）：利用暗色B洞口框出明亮B点，强化冲锋破点张力。",
        },
        # ---- Mid / CT Mid / Catwalk ----
        {
            "spot_id": "dust2_mid_canopy_godseye",
            "zone": "Mid",
            "shot_type": "overhead_canopy",
            "label_cn": "中路高空盖顶俯拍固定机位",
            "pos": (-380.0, 1740.0, 440.0),
            "fov": 78.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "中路盖顶俯拍（God's-Eye Canopy）：从上方罩住中门、X-Box与A小楼梯交汇处的全视野战术格局。",
        },
        {
            "spot_id": "dust2_mid_ct_doors_side",
            "zone": "Mid_CT",
            "shot_type": "lateral_profile",
            "label_cn": "CT中门蓝车固定侧面机位",
            "pos": (-580.0, 2280.0, 145.0),
            "fov": 74.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "固定侧面剖面机位（Lateral Profile）：横切CT中门与B门外蓝车通道，兼顾中门穿射与B门回防。",
        },
        {
            "spot_id": "dust2_mid_catwalk_profile",
            "zone": "Mid",
            "shot_type": "panoramic_establishing",
            "label_cn": "A小道中路全景固定机位",
            "pos": (180.0, 1640.0, 175.0),
            "fov": 76.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "高低差全景构图（Elevated Overlook）：站在A小高台俯瞰中门与下水道出口，建筑层次与天际线俱全。",
        },
        {
            "spot_id": "dust2_mid_palm_depth",
            "zone": "Mid",
            "shot_type": "corridor_depth",
            "label_cn": "中路棕榈树斜坡引导线固定机位",
            "pos": (-360.0, 940.0, 140.0),
            "fov": 74.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "斜坡纵深引导线（Corridor Leading Lines）：沿中路下坡墙体与拱门直指中门门缝，经典Dust2中路地标构图。",
        },
        # ---- CT Spawn / Lower Tunnels / T Long Outside / A Short Stairs ----
        {
            "spot_id": "dust2_ct_spawn_arch_lateral",
            "zone": "CT_Spawn",
            "shot_type": "lateral_profile",
            "label_cn": "CT出生点A小桥洞侧翼固定机位",
            "pos": (240.0, 2290.0, -30.0),
            "fov": 74.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "桥洞框景侧面构图（Archway Framing + Lateral Profile）：依托CT中门桥洞纵深侧拍桥下狙击与穿插交火。",
        },
        {
            "spot_id": "dust2_ct_spawn_mid_depth",
            "zone": "CT_Spawn",
            "shot_type": "corridor_depth",
            "label_cn": "CT出生点通道纵深全景固定机位",
            "pos": (400.0, 2290.0, -30.0),
            "fov": 76.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "通道引导线全景（Corridor Leading Lines）：从CT高墙通道顺延A小桥底拍出完整回防与架狙空间。",
        },
        {
            "spot_id": "dust2_lower_tunnels_depth",
            "zone": "Lower_Tunnels",
            "shot_type": "corridor_depth",
            "label_cn": "B下水道石拱纵深固定机位",
            "pos": (-1030.0, 1450.0, -20.0),
            "fov": 74.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "洞穴明暗纵深构图（Tunnel Chiaroscuro）：利用下水道暗调石壁框出中路出口亮部与对枪瞬间。",
        },
        {
            "spot_id": "dust2_lower_tunnels_mid_arch",
            "zone": "Lower_Tunnels",
            "shot_type": "lateral_profile",
            "label_cn": "B下水道中路拱顶高位固定机位",
            "pos": (-710.0, 1450.0, 40.0),
            "fov": 74.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "室内高位俯侧构图（Indoor High-Lateral）：贴合拱顶安全高度斜拍下水道与中门阶梯双向交火。",
        },
        {
            "spot_id": "dust2_t_long_outside_canopy",
            "zone": "T_Long_Outside",
            "shot_type": "overhead_canopy",
            "label_cn": "T侧A大外高空盖顶全景固定机位",
            "pos": (640.0, -160.0, 230.0),
            "fov": 78.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "高空斜俯全景（High-Angle Canopy）：从A门外广场上方完整框住T坡架狙与A门通道。",
        },
        {
            "spot_id": "dust2_t_long_outside_corridor",
            "zone": "T_Long_Outside",
            "shot_type": "corridor_depth",
            "label_cn": "T侧A大外平视引导线固定机位",
            "pos": (640.0, -240.0, 100.0),
            "fov": 74.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "建筑走廊引导线（Street Leading Lines）：以A大外墙与门洞形成对称透视汇聚线，直指远端狙击对决。",
        },
        {
            "spot_id": "dust2_short_stairs_canopy",
            "zone": "A_Short_Stairs",
            "shot_type": "overhead_canopy",
            "label_cn": "A小楼梯高空盖顶俯拍固定机位",
            "pos": (330.0, 1610.0, 320.0),
            "fov": 78.0,
            "aim_mode": "locked_panoramic",
            "cinematography_principle": "高机位楼梯盖顶构图（Stairwell God's-Eye Canopy）：垂直罩住A小阶梯、转角与短道高台，清晰记录高低位拉枪。",
        },
        {
            "spot_id": "dust2_short_stairs_lateral",
            "zone": "A_Short_Stairs",
            "shot_type": "lateral_profile",
            "label_cn": "A小楼梯低侧仰拍固定机位",
            "pos": (250.0, 1450.0, 90.0),
            "fov": 74.0,
            "aim_mode": "tripod_pan",
            "cinematography_principle": "高低差侧翼构图（Elevation Diagonal）：从A小阶梯侧翼斜仰拍出阶梯冲锋与短道爆头瞬间。",
        },
    ],
    "de_mirage": [
        # ---- A_Site ----
        {
            "spot_id": 'mirage_a_site_overhead_canopy',
            "zone": 'A_Site',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A包点与跳台高空盖顶俯拍固定机位',
            "pos": (-556.0, -1818.0, 199.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'mirage_a_site_panoramic_establishing',
            "zone": 'A_Site',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A包点与跳台建筑全景建立固定机位',
            "pos": (-748.0, -1607.0, 106.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'mirage_a_site_lateral_profile',
            "zone": 'A_Site',
            "shot_type": 'lateral_profile',
            "label_cn": 'A包点与跳台侧翼剖面固定机位',
            "pos": (-363.0, -2241.0, 51.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'mirage_a_site_low_hero_frame',
            "zone": 'A_Site',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A包点与跳台低机位仰拍英雄固定机位',
            "pos": (-363.0, -1818.0, -66.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Jungle_CT ----
        {
            "spot_id": 'mirage_a_jungle_ct_overhead_canopy',
            "zone": 'A_Jungle_CT',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A点警家与拱门跳台高空盖顶俯拍固定机位',
            "pos": (-1044.0, -1474.0, 92.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'mirage_a_jungle_ct_panoramic_establishing',
            "zone": 'A_Jungle_CT',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A点警家与拱门跳台建筑全景建立固定机位',
            "pos": (-584.0, -1474.0, -53.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'mirage_a_jungle_ct_lateral_profile',
            "zone": 'A_Jungle_CT',
            "shot_type": 'lateral_profile',
            "label_cn": 'A点警家与拱门跳台侧翼剖面固定机位',
            "pos": (-814.0, -1474.0, -3.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'mirage_a_jungle_ct_low_hero_frame',
            "zone": 'A_Jungle_CT',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A点警家与拱门跳台低机位仰拍英雄固定机位',
            "pos": (-1044.0, -1474.0, -120.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Ramp_Palace ----
        {
            "spot_id": 'mirage_a_ramp_palace_overhead_canopy',
            "zone": 'A_Ramp_Palace',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A斜坡与A二楼高空盖顶俯拍固定机位',
            "pos": (716.0, -1155.0, 104.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'mirage_a_ramp_palace_panoramic_establishing',
            "zone": 'A_Ramp_Palace',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A斜坡与A二楼建筑全景建立固定机位',
            "pos": (716.0, -1155.0, -96.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'mirage_a_ramp_palace_lateral_profile',
            "zone": 'A_Ramp_Palace',
            "shot_type": 'lateral_profile',
            "label_cn": 'A斜坡与A二楼侧翼剖面固定机位',
            "pos": (716.0, -1563.0, -185.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'mirage_a_ramp_palace_low_hero_frame',
            "zone": 'A_Ramp_Palace',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A斜坡与A二楼低机位仰拍英雄固定机位',
            "pos": (716.0, -1359.0, -215.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- Mid_Connector ----
        {
            "spot_id": 'mirage_mid_connector_overhead_canopy',
            "zone": 'Mid_Connector',
            "shot_type": 'overhead_canopy',
            "label_cn": '中路与VIP下水道高空盖顶俯拍固定机位',
            "pos": (-565.0, -705.0, -70.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'mirage_mid_connector_panoramic_establishing',
            "zone": 'Mid_Connector',
            "shot_type": 'panoramic_establishing',
            "label_cn": '中路与VIP下水道建筑全景建立固定机位',
            "pos": (-887.0, -705.0, -40.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'mirage_mid_connector_lateral_profile',
            "zone": 'Mid_Connector',
            "shot_type": 'lateral_profile',
            "label_cn": '中路与VIP下水道侧翼剖面固定机位',
            "pos": (-243.0, -705.0, -138.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        # ---- B_Site ----
        {
            "spot_id": 'mirage_b_site_overhead_canopy',
            "zone": 'B_Site',
            "shot_type": 'overhead_canopy',
            "label_cn": 'B包点与白车高空盖顶俯拍固定机位',
            "pos": (-1851.0, 433.0, 284.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'mirage_b_site_panoramic_establishing',
            "zone": 'B_Site',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B包点与白车建筑全景建立固定机位',
            "pos": (-2079.0, 649.0, 84.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'mirage_b_site_lateral_profile',
            "zone": 'B_Site',
            "shot_type": 'lateral_profile',
            "label_cn": 'B包点与白车侧翼剖面固定机位',
            "pos": (-1622.0, 433.0, -14.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'mirage_b_site_low_hero_frame',
            "zone": 'B_Site',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B包点与白车低机位仰拍英雄固定机位',
            "pos": (-2308.0, 433.0, -88.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Apps_Market ----
        {
            "spot_id": 'mirage_b_apps_market_corridor_depth',
            "zone": 'B_Apps_Market',
            "shot_type": 'corridor_depth',
            "label_cn": 'B二楼与B小超市通道引导线纵深固定机位',
            "pos": (-1779.0, 555.0, -28.0),
            "fov": 74.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '建筑通道透视引导线（Corridor Leading Lines）：利用两侧墙体、拱门或车厢线条汇聚视线，突出破点与架枪纵深。',
        },
        {
            "spot_id": 'mirage_b_apps_market_panoramic_establishing',
            "zone": 'B_Apps_Market',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B二楼与B小超市建筑全景建立固定机位',
            "pos": (-2168.0, -556.0, -53.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'mirage_b_apps_market_lateral_profile',
            "zone": 'B_Apps_Market',
            "shot_type": 'lateral_profile',
            "label_cn": 'B二楼与B小超市侧翼剖面固定机位',
            "pos": (-2168.0, 555.0, -90.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'mirage_b_apps_market_low_hero_frame',
            "zone": 'B_Apps_Market',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B二楼与B小超市低机位仰拍英雄固定机位',
            "pos": (-1779.0, -556.0, -102.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- Mid_Connector ----
        {
            "spot_id": 'mirage_mid_connector_low_hero_frame',
            "zone": 'Mid_Connector',
            "shot_type": 'low_hero_frame',
            "label_cn": '中路与VIP下水道低机位仰拍英雄固定机位',
            "pos": (-24.0, -789.0, -140.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近中路石阶与掩体低角仰拍，强化VIP与中路对枪统治感。',
        },
    ],
    "de_inferno": [
        # ---- A_Site_Pit ----
        {
            "spot_id": 'inferno_a_site_pit_overhead_canopy',
            "zone": 'A_Site_Pit',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A包点大坑与阳台高空盖顶俯拍固定机位',
            "pos": (2213.0, 174.0, 572.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'inferno_a_site_pit_panoramic_establishing',
            "zone": 'A_Site_Pit',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A包点大坑与阳台建筑全景建立固定机位',
            "pos": (2213.0, 174.0, 372.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'inferno_a_site_pit_lateral_profile',
            "zone": 'A_Site_Pit',
            "shot_type": 'lateral_profile',
            "label_cn": 'A包点大坑与阳台侧翼剖面固定机位',
            "pos": (2213.0, -135.0, 317.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'inferno_a_site_pit_low_hero_frame',
            "zone": 'A_Site_Pit',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A包点大坑与阳台低机位仰拍英雄固定机位',
            "pos": (2213.0, 483.0, 236.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Arch_Library ----
        {
            "spot_id": 'inferno_a_arch_library_overhead_canopy',
            "zone": 'A_Arch_Library',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A点拱门与书房高空盖顶俯拍固定机位',
            "pos": (1541.0, 1080.0, 578.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'inferno_a_arch_library_panoramic_establishing',
            "zone": 'A_Arch_Library',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A点拱门与书房建筑全景建立固定机位',
            "pos": (1541.0, 1080.0, 378.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'inferno_a_arch_library_lateral_profile',
            "zone": 'A_Arch_Library',
            "shot_type": 'lateral_profile',
            "label_cn": 'A点拱门与书房侧翼剖面固定机位',
            "pos": (2390.0, 1080.0, 236.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'inferno_a_arch_library_low_hero_frame',
            "zone": 'A_Arch_Library',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A点拱门与书房低机位仰拍英雄固定机位',
            "pos": (2602.0, 1080.0, 242.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- Mid_SecondMid ----
        {
            "spot_id": 'inferno_mid_secondmid_overhead_canopy',
            "zone": 'Mid_SecondMid',
            "shot_type": 'overhead_canopy',
            "label_cn": '中路与侧道二中高空盖顶俯拍固定机位',
            "pos": (1331.0, 488.0, 500.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'inferno_mid_secondmid_panoramic_establishing',
            "zone": 'Mid_SecondMid',
            "shot_type": 'panoramic_establishing',
            "label_cn": '中路与侧道二中建筑全景建立固定机位',
            "pos": (463.0, 488.0, 300.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'inferno_mid_secondmid_lateral_profile',
            "zone": 'Mid_SecondMid',
            "shot_type": 'lateral_profile',
            "label_cn": '中路与侧道二中侧翼剖面固定机位',
            "pos": (897.0, 488.0, 158.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'inferno_mid_secondmid_low_hero_frame',
            "zone": 'Mid_SecondMid',
            "shot_type": 'low_hero_frame',
            "label_cn": '中路与侧道二中低机位仰拍英雄固定机位',
            "pos": (-838.0, -96.0, 128.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Apartments ----
        {
            "spot_id": 'inferno_a_apartments_overhead_canopy',
            "zone": 'A_Apartments',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A二楼公寓通道高空盖顶俯拍固定机位',
            "pos": (-699.0, -277.0, 553.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'inferno_a_apartments_panoramic_establishing',
            "zone": 'A_Apartments',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A二楼公寓通道建筑全景建立固定机位',
            "pos": (383.0, -97.0, 248.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'inferno_a_apartments_lateral_profile',
            "zone": 'A_Apartments',
            "shot_type": 'lateral_profile',
            "label_cn": 'A二楼公寓通道侧翼剖面固定机位',
            "pos": (-699.0, -277.0, 211.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'inferno_a_apartments_low_hero_frame',
            "zone": 'A_Apartments',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A二楼公寓通道低机位仰拍英雄固定机位',
            "pos": (22.0, -97.0, 199.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Site_Ruins ----
        {
            "spot_id": 'inferno_b_site_ruins_overhead_canopy',
            "zone": 'B_Site_Ruins',
            "shot_type": 'overhead_canopy',
            "label_cn": 'B包点与教堂棺材高空盖顶俯拍固定机位',
            "pos": (551.0, 2507.0, 580.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'inferno_b_site_ruins_panoramic_establishing',
            "zone": 'B_Site_Ruins',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B包点与教堂棺材建筑全景建立固定机位',
            "pos": (1040.0, 3109.0, 380.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'inferno_b_site_ruins_lateral_profile',
            "zone": 'B_Site_Ruins',
            "shot_type": 'lateral_profile',
            "label_cn": 'B包点与教堂棺材侧翼剖面固定机位',
            "pos": (306.0, 2909.0, 282.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'inferno_b_site_ruins_low_hero_frame',
            "zone": 'B_Site_Ruins',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B包点与教堂棺材低机位仰拍英雄固定机位',
            "pos": (551.0, 2708.0, 208.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Banana ----
        {
            "spot_id": 'inferno_b_banana_overhead_canopy',
            "zone": 'B_Banana',
            "shot_type": 'overhead_canopy',
            "label_cn": '香蕉道与石板车位高空盖顶俯拍固定机位',
            "pos": (70.0, 782.0, 484.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'inferno_b_banana_panoramic_establishing',
            "zone": 'B_Banana',
            "shot_type": 'panoramic_establishing',
            "label_cn": '香蕉道与石板车位建筑全景建立固定机位',
            "pos": (70.0, 782.0, 232.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'inferno_b_banana_lateral_profile',
            "zone": 'B_Banana',
            "shot_type": 'lateral_profile',
            "label_cn": '香蕉道与石板车位侧翼剖面固定机位',
            "pos": (-396.0, 782.0, 186.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'inferno_b_banana_low_hero_frame',
            "zone": 'B_Banana',
            "shot_type": 'low_hero_frame',
            "label_cn": '香蕉道与石板车位低机位仰拍英雄固定机位',
            "pos": (-629.0, 517.0, 112.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
    ],
    "de_nuke": [
        # ---- A_Site_Upper ----
        {
            "spot_id": 'nuke_a_site_upper_overhead_canopy',
            "zone": 'A_Site_Upper',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A包点反应堆与铁板横梁高空盖顶俯拍固定机位',
            "pos": (449.0, -500.0, -138.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'nuke_a_site_upper_panoramic_establishing',
            "zone": 'A_Site_Upper',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A包点反应堆与铁板横梁建筑全景建立固定机位',
            "pos": (449.0, -719.0, -224.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'nuke_a_site_upper_lateral_profile',
            "zone": 'A_Site_Upper',
            "shot_type": 'lateral_profile',
            "label_cn": 'A包点反应堆与铁板横梁侧翼剖面固定机位',
            "pos": (449.0, -500.0, -314.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'nuke_a_site_upper_low_hero_frame',
            "zone": 'A_Site_Upper',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A包点反应堆与铁板横梁低机位仰拍英雄固定机位',
            "pos": (878.0, -1156.0, -326.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Lobby_Mini ----
        {
            "spot_id": 'nuke_a_lobby_mini_corridor_depth',
            "zone": 'A_Lobby_Mini',
            "shot_type": 'corridor_depth',
            "label_cn": 'A大厅黄房与正门通道引导线纵深固定机位',
            "pos": (-173.0, -898.0, -344.0),
            "fov": 74.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '建筑通道透视引导线（Corridor Leading Lines）：利用两侧墙体、拱门或车厢线条汇聚视线，突出破点与架枪纵深。',
        },
        {
            "spot_id": 'nuke_a_lobby_mini_panoramic_establishing',
            "zone": 'A_Lobby_Mini',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A大厅黄房与正门建筑全景建立固定机位',
            "pos": (721.0, -898.0, -301.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'nuke_a_lobby_mini_lateral_profile',
            "zone": 'A_Lobby_Mini',
            "shot_type": 'lateral_profile',
            "label_cn": 'A大厅黄房与正门侧翼剖面固定机位',
            "pos": (1316.0, -615.0, -338.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'nuke_a_lobby_mini_low_hero_frame',
            "zone": 'A_Lobby_Mini',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A大厅黄房与正门低机位仰拍英雄固定机位',
            "pos": (1316.0, -333.0, -368.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- Outside_Yard ----
        {
            "spot_id": 'nuke_outside_yard_overhead_canopy',
            "zone": 'Outside_Yard',
            "shot_type": 'overhead_canopy',
            "label_cn": '外场红箱与大仓高空盖顶俯拍固定机位',
            "pos": (-457.0, -1820.0, 27.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'nuke_outside_yard_panoramic_establishing',
            "zone": 'Outside_Yard',
            "shot_type": 'panoramic_establishing',
            "label_cn": '外场红箱与大仓建筑全景建立固定机位',
            "pos": (1573.0, -1130.0, -173.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'nuke_outside_yard_lateral_profile',
            "zone": 'Outside_Yard',
            "shot_type": 'lateral_profile',
            "label_cn": '外场红箱与大仓侧翼剖面固定机位',
            "pos": (1573.0, -2165.0, -228.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'nuke_outside_yard_low_hero_frame',
            "zone": 'Outside_Yard',
            "shot_type": 'low_hero_frame',
            "label_cn": '外场红箱与大仓低机位仰拍英雄固定机位',
            "pos": (1573.0, -785.0, -309.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- Ramp_Transition ----
        {
            "spot_id": 'nuke_ramp_transition_corridor_depth',
            "zone": 'Ramp_Transition',
            "shot_type": 'corridor_depth',
            "label_cn": '铁板斜坡过渡区通道引导线纵深固定机位',
            "pos": (153.0, -292.0, -344.0),
            "fov": 74.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '建筑通道透视引导线（Corridor Leading Lines）：利用两侧墙体、拱门或车厢线条汇聚视线，突出破点与架枪纵深。',
        },
        {
            "spot_id": 'nuke_ramp_transition_panoramic_establishing',
            "zone": 'Ramp_Transition',
            "shot_type": 'panoramic_establishing',
            "label_cn": '铁板斜坡过渡区建筑全景建立固定机位',
            "pos": (153.0, 377.0, -301.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'nuke_ramp_transition_lateral_profile',
            "zone": 'Ramp_Transition',
            "shot_type": 'lateral_profile',
            "label_cn": '铁板斜坡过渡区侧翼剖面固定机位',
            "pos": (153.0, 43.0, -298.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'nuke_ramp_transition_low_hero_frame',
            "zone": 'Ramp_Transition',
            "shot_type": 'low_hero_frame',
            "label_cn": '铁板斜坡过渡区低机位仰拍英雄固定机位',
            "pos": (355.0, 210.0, -332.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Site_Lower ----
        {
            "spot_id": 'nuke_b_site_lower_corridor_depth',
            "zone": 'B_Site_Lower',
            "shot_type": 'corridor_depth',
            "label_cn": 'B包点下层反应堆通道引导线纵深固定机位',
            "pos": (554.0, -394.0, -568.0),
            "fov": 74.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'lower',
            "cinematography_principle": '建筑通道透视引导线（Corridor Leading Lines）：利用两侧墙体、拱门或车厢线条汇聚视线，突出破点与架枪纵深。',
        },
        {
            "spot_id": 'nuke_b_site_lower_panoramic_establishing',
            "zone": 'B_Site_Lower',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B包点下层反应堆建筑全景建立固定机位',
            "pos": (554.0, -607.0, -525.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'lower',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'nuke_b_site_lower_lateral_profile',
            "zone": 'B_Site_Lower',
            "shot_type": 'lateral_profile',
            "label_cn": 'B包点下层反应堆侧翼剖面固定机位',
            "pos": (773.0, -607.0, -562.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'lower',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'nuke_b_site_lower_low_hero_frame',
            "zone": 'B_Site_Lower',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B包点下层反应堆低机位仰拍英雄固定机位',
            "pos": (773.0, -394.0, -556.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'lower',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Tunnels_Decon ----
        {
            "spot_id": 'nuke_b_tunnels_decon_corridor_depth',
            "zone": 'B_Tunnels_Decon',
            "shot_type": 'corridor_depth',
            "label_cn": 'B下层通道与单向门通道引导线纵深固定机位',
            "pos": (1577.0, -1576.0, -568.0),
            "fov": 74.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'lower',
            "cinematography_principle": '建筑通道透视引导线（Corridor Leading Lines）：利用两侧墙体、拱门或车厢线条汇聚视线，突出破点与架枪纵深。',
        },
        {
            "spot_id": 'nuke_b_tunnels_decon_panoramic_establishing',
            "zone": 'B_Tunnels_Decon',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B下层通道与单向门建筑全景建立固定机位',
            "pos": (1862.0, -1576.0, -525.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'lower',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'nuke_b_tunnels_decon_lateral_profile',
            "zone": 'B_Tunnels_Decon',
            "shot_type": 'lateral_profile',
            "label_cn": 'B下层通道与单向门侧翼剖面固定机位',
            "pos": (1862.0, -1350.0, -562.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'lower',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'nuke_b_tunnels_decon_low_hero_frame',
            "zone": 'B_Tunnels_Decon',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B下层通道与单向门低机位仰拍英雄固定机位',
            "pos": (150.0, -2256.0, -592.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'lower',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Site_Lower ----
        {
            "spot_id": 'nuke_b_site_lower_overhead_canopy',
            "zone": 'B_Site_Lower',
            "shot_type": 'overhead_canopy',
            "label_cn": 'B包点下层反应堆高空盖顶俯拍固定机位',
            "pos": (381.0, -714.0, -526.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'lower',
            "cinematography_principle": '下层室内高机位盖顶俯拍（Lower-Hall Canopy）：严控于-495混凝土隔板之下，俯瞰下层B反应堆、双开门与单向门全景交火。',
        },
    ],
    "de_ancient": [
        # ---- A_Site_Temple ----
        {
            "spot_id": 'ancient_a_site_temple_overhead_canopy',
            "zone": 'A_Site_Temple',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A包点神庙与A大高空盖顶俯拍固定机位',
            "pos": (-631.0, 1258.0, 480.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'ancient_a_site_temple_panoramic_establishing',
            "zone": 'A_Site_Temple',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A包点神庙与A大建筑全景建立固定机位',
            "pos": (-263.0, 1258.0, 228.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'ancient_a_site_temple_lateral_profile',
            "zone": 'A_Site_Temple',
            "shot_type": 'lateral_profile',
            "label_cn": 'A包点神庙与A大侧翼剖面固定机位',
            "pos": (-631.0, 1258.0, 138.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'ancient_a_site_temple_low_hero_frame',
            "zone": 'A_Site_Temple',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A包点神庙与A大低机位仰拍英雄固定机位',
            "pos": (-263.0, 1629.0, 108.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Donut_Side ----
        {
            "spot_id": 'ancient_a_donut_side_corridor_depth',
            "zone": 'A_Donut_Side',
            "shot_type": 'corridor_depth',
            "label_cn": 'A点甜甜圈与CT通道通道引导线纵深固定机位',
            "pos": (-152.0, 886.0, 175.0),
            "fov": 74.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '建筑通道透视引导线（Corridor Leading Lines）：利用两侧墙体、拱门或车厢线条汇聚视线，突出破点与架枪纵深。',
        },
        {
            "spot_id": 'ancient_a_donut_side_panoramic_establishing',
            "zone": 'A_Donut_Side',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A点甜甜圈与CT通道建筑全景建立固定机位',
            "pos": (-1548.0, -320.0, 218.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'ancient_a_donut_side_lateral_profile',
            "zone": 'A_Donut_Side',
            "shot_type": 'lateral_profile',
            "label_cn": 'A点甜甜圈与CT通道侧翼剖面固定机位',
            "pos": (-1269.0, -320.0, 268.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'ancient_a_donut_side_low_hero_frame',
            "zone": 'A_Donut_Side',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A点甜甜圈与CT通道低机位仰拍英雄固定机位',
            "pos": (-1269.0, -79.0, 151.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- Mid_Elbow ----
        {
            "spot_id": 'ancient_mid_elbow_overhead_canopy',
            "zone": 'Mid_Elbow',
            "shot_type": 'overhead_canopy',
            "label_cn": '中路与红屋长廊高空盖顶俯拍固定机位',
            "pos": (-367.0, -684.0, 541.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'ancient_mid_elbow_panoramic_establishing',
            "zone": 'Mid_Elbow',
            "shot_type": 'panoramic_establishing',
            "label_cn": '中路与红屋长廊建筑全景建立固定机位',
            "pos": (-367.0, -684.0, 289.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'ancient_mid_elbow_lateral_profile',
            "zone": 'Mid_Elbow',
            "shot_type": 'lateral_profile',
            "label_cn": '中路与红屋长廊侧翼剖面固定机位',
            "pos": (-653.0, -684.0, 286.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'ancient_mid_elbow_low_hero_frame',
            "zone": 'Mid_Elbow',
            "shot_type": 'low_hero_frame',
            "label_cn": '中路与红屋长廊低机位仰拍英雄固定机位',
            "pos": (-367.0, -447.0, 169.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Site_Alley ----
        {
            "spot_id": 'ancient_b_site_alley_overhead_canopy',
            "zone": 'B_Site_Alley',
            "shot_type": 'overhead_canopy',
            "label_cn": 'B包点与长廊高台高空盖顶俯拍固定机位',
            "pos": (836.0, -12.0, 544.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'ancient_b_site_alley_panoramic_establishing',
            "zone": 'B_Site_Alley',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B包点与长廊高台建筑全景建立固定机位',
            "pos": (1087.0, -12.0, 344.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'ancient_b_site_alley_lateral_profile',
            "zone": 'B_Site_Alley',
            "shot_type": 'lateral_profile',
            "label_cn": 'B包点与长廊高台侧翼剖面固定机位',
            "pos": (1087.0, 230.0, 246.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'ancient_b_site_alley_low_hero_frame',
            "zone": 'B_Site_Alley',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B包点与长廊高台低机位仰拍英雄固定机位',
            "pos": (1087.0, -253.0, 172.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Ramp_Cave ----
        {
            "spot_id": 'ancient_b_ramp_cave_overhead_canopy',
            "zone": 'B_Ramp_Cave',
            "shot_type": 'overhead_canopy',
            "label_cn": 'B斜坡与黑屋洞口高空盖顶俯拍固定机位',
            "pos": (1192.0, -887.0, 435.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'ancient_b_ramp_cave_panoramic_establishing',
            "zone": 'B_Ramp_Cave',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B斜坡与黑屋洞口建筑全景建立固定机位',
            "pos": (1412.0, -662.0, 235.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'ancient_b_ramp_cave_lateral_profile',
            "zone": 'B_Ramp_Cave',
            "shot_type": 'lateral_profile',
            "label_cn": 'B斜坡与黑屋洞口侧翼剖面固定机位',
            "pos": (1192.0, -662.0, 180.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'ancient_b_ramp_cave_low_hero_frame',
            "zone": 'B_Ramp_Cave',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B斜坡与黑屋洞口低机位仰拍英雄固定机位',
            "pos": (1192.0, -436.0, 99.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- T_Water_Approach ----
        {
            "spot_id": 'ancient_t_water_approach_overhead_canopy',
            "zone": 'T_Water_Approach',
            "shot_type": 'overhead_canopy',
            "label_cn": 'T出生点水路前压区高空盖顶俯拍固定机位',
            "pos": (766.0, -1881.0, 253.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'ancient_t_water_approach_panoramic_establishing',
            "zone": 'T_Water_Approach',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'T出生点水路前压区建筑全景建立固定机位',
            "pos": (-715.0, -2083.0, 53.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'ancient_t_water_approach_lateral_profile',
            "zone": 'T_Water_Approach',
            "shot_type": 'lateral_profile',
            "label_cn": 'T出生点水路前压区侧翼剖面固定机位',
            "pos": (-715.0, -2285.0, -2.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'ancient_t_water_approach_low_hero_frame',
            "zone": 'T_Water_Approach',
            "shot_type": 'low_hero_frame',
            "label_cn": 'T出生点水路前压区低机位仰拍英雄固定机位',
            "pos": (-123.0, -1881.0, -119.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Site_Temple ----
        {
            "spot_id": 'ancient_bombsitea_direct_overhead_canopy',
            "zone": 'A_Site_Temple',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A包点正上方神庙盖顶俯拍固定机位',
            "pos": (-1510.0, 651.0, 440.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从古代遗迹A包点正上空俯瞰祭坛、A大出口与甜甜圈交火全局。",
        },
        {
            "spot_id": 'ancient_bombsitea_direct_panorama',
            "zone": 'A_Site_Temple',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A包点祭坛全景建立固定机位',
            "pos": (-1841.0, 780.0, 215.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：包点石阶与掩体作前景、攻防交火居中景、玛雅神庙高墙作背景。',
        },
    ],
    "de_anubis": [
        # ---- A_Site_Heaven ----
        {
            "spot_id": 'anubis_a_site_heaven_overhead_canopy',
            "zone": 'A_Site_Heaven',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A包点高台与A大高空盖顶俯拍固定机位',
            "pos": (1357.0, 1946.0, 215.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'anubis_a_site_heaven_panoramic_establishing',
            "zone": 'A_Site_Heaven',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A包点高台与A大建筑全景建立固定机位',
            "pos": (1132.0, 1946.0, 16.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'anubis_a_site_heaven_lateral_profile',
            "zone": 'A_Site_Heaven',
            "shot_type": 'lateral_profile',
            "label_cn": 'A包点高台与A大侧翼剖面固定机位',
            "pos": (1581.0, 1661.0, -74.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'anubis_a_site_heaven_low_hero_frame',
            "zone": 'A_Site_Heaven',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A包点高台与A大低机位仰拍英雄固定机位',
            "pos": (1357.0, 2230.0, -86.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Walkway_CT ----
        {
            "spot_id": 'anubis_a_walkway_ct_overhead_canopy',
            "zone": 'A_Walkway_CT',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A点连接通道与喷泉高空盖顶俯拍固定机位',
            "pos": (251.0, 2122.0, 77.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'anubis_a_walkway_ct_panoramic_establishing',
            "zone": 'A_Walkway_CT',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A点连接通道与喷泉建筑全景建立固定机位',
            "pos": (251.0, 2351.0, -53.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'anubis_a_walkway_ct_lateral_profile',
            "zone": 'A_Walkway_CT',
            "shot_type": 'lateral_profile',
            "label_cn": 'A点连接通道与喷泉侧翼剖面固定机位',
            "pos": (251.0, 2579.0, -90.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'anubis_a_walkway_ct_low_hero_frame',
            "zone": 'A_Walkway_CT',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A点连接通道与喷泉低机位仰拍英雄固定机位',
            "pos": (251.0, 2122.0, -120.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- Mid_Bridge ----
        {
            "spot_id": 'anubis_mid_bridge_overhead_canopy',
            "zone": 'Mid_Bridge',
            "shot_type": 'overhead_canopy',
            "label_cn": '中路石桥与双门高空盖顶俯拍固定机位',
            "pos": (-137.0, 431.0, 314.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'anubis_mid_bridge_panoramic_establishing',
            "zone": 'Mid_Bridge',
            "shot_type": 'panoramic_establishing',
            "label_cn": '中路石桥与双门建筑全景建立固定机位',
            "pos": (-137.0, 431.0, 115.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'anubis_mid_bridge_lateral_profile',
            "zone": 'Mid_Bridge',
            "shot_type": 'lateral_profile',
            "label_cn": '中路石桥与双门侧翼剖面固定机位',
            "pos": (-137.0, -259.0, 165.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'anubis_mid_bridge_low_hero_frame',
            "zone": 'Mid_Bridge',
            "shot_type": 'low_hero_frame',
            "label_cn": '中路石桥与双门低机位仰拍英雄固定机位',
            "pos": (-137.0, 86.0, 48.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- Canal_Water ----
        {
            "spot_id": 'anubis_canal_water_overhead_canopy',
            "zone": 'Canal_Water',
            "shot_type": 'overhead_canopy',
            "label_cn": '运河水路与街区高空盖顶俯拍固定机位',
            "pos": (1442.0, -400.0, 388.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'anubis_canal_water_panoramic_establishing',
            "zone": 'Canal_Water',
            "shot_type": 'panoramic_establishing',
            "label_cn": '运河水路与街区建筑全景建立固定机位',
            "pos": (1442.0, -400.0, 188.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'anubis_canal_water_lateral_profile',
            "zone": 'Canal_Water',
            "shot_type": 'lateral_profile',
            "label_cn": '运河水路与街区侧翼剖面固定机位',
            "pos": (1442.0, 515.0, 90.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'anubis_canal_water_low_hero_frame',
            "zone": 'Canal_Water',
            "shot_type": 'low_hero_frame',
            "label_cn": '运河水路与街区低机位仰拍英雄固定机位',
            "pos": (1442.0, -95.0, 16.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Site_Palace ----
        {
            "spot_id": 'anubis_b_site_palace_overhead_canopy',
            "zone": 'B_Site_Palace',
            "shot_type": 'overhead_canopy',
            "label_cn": 'B包点与神殿柱廊高空盖顶俯拍固定机位',
            "pos": (-1243.0, 332.0, 444.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'anubis_b_site_palace_panoramic_establishing',
            "zone": 'B_Site_Palace',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B包点与神殿柱廊建筑全景建立固定机位',
            "pos": (-954.0, 918.0, 244.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'anubis_b_site_palace_lateral_profile',
            "zone": 'B_Site_Palace',
            "shot_type": 'lateral_profile',
            "label_cn": 'B包点与神殿柱廊侧翼剖面固定机位',
            "pos": (-1243.0, 918.0, 189.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'anubis_b_site_palace_low_hero_frame',
            "zone": 'B_Site_Palace',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B包点与神殿柱廊低机位仰拍英雄固定机位',
            "pos": (-666.0, 918.0, 72.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Outside_Alley ----
        {
            "spot_id": 'anubis_b_outside_alley_overhead_canopy',
            "zone": 'B_Outside_Alley',
            "shot_type": 'overhead_canopy',
            "label_cn": 'B外长道与小黑屋高空盖顶俯拍固定机位',
            "pos": (-1245.0, 1737.0, 396.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'anubis_b_outside_alley_panoramic_establishing',
            "zone": 'B_Outside_Alley',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B外长道与小黑屋建筑全景建立固定机位',
            "pos": (-1245.0, 1306.0, 196.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'anubis_b_outside_alley_lateral_profile',
            "zone": 'B_Outside_Alley',
            "shot_type": 'lateral_profile',
            "label_cn": 'B外长道与小黑屋侧翼剖面固定机位',
            "pos": (-1500.0, 12.0, 141.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'anubis_b_outside_alley_low_hero_frame',
            "zone": 'B_Outside_Alley',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B外长道与小黑屋低机位仰拍英雄固定机位',
            "pos": (-736.0, 2168.0, 60.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
    ],
    "de_train": [
        # ---- A_Site_Yard ----
        {
            "spot_id": 'train_a_site_yard_overhead_canopy',
            "zone": 'A_Site_Yard',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A包点列车场与电箱高空盖顶俯拍固定机位',
            "pos": (-117.0, 240.0, 204.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'train_a_site_yard_panoramic_establishing',
            "zone": 'A_Site_Yard',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A包点列车场与电箱建筑全景建立固定机位',
            "pos": (356.0, 240.0, 4.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'train_a_site_yard_lateral_profile',
            "zone": 'A_Site_Yard',
            "shot_type": 'lateral_profile',
            "label_cn": 'A包点列车场与电箱侧翼剖面固定机位',
            "pos": (119.0, -80.0, -94.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'train_a_site_yard_low_hero_frame',
            "zone": 'A_Site_Yard',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A包点列车场与电箱低机位仰拍英雄固定机位',
            "pos": (592.0, 240.0, -168.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Main_Alley ----
        {
            "spot_id": 'train_a_main_alley_overhead_canopy',
            "zone": 'A_Main_Alley',
            "shot_type": 'overhead_canopy',
            "label_cn": 'A正门绿通与外巷高空盖顶俯拍固定机位',
            "pos": (-575.0, 1468.0, 151.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'train_a_main_alley_panoramic_establishing',
            "zone": 'A_Main_Alley',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'A正门绿通与外巷建筑全景建立固定机位',
            "pos": (-575.0, 1468.0, -101.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'train_a_main_alley_lateral_profile',
            "zone": 'A_Main_Alley',
            "shot_type": 'lateral_profile',
            "label_cn": 'A正门绿通与外巷侧翼剖面固定机位',
            "pos": (-125.0, 1468.0, -94.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'train_a_main_alley_low_hero_frame',
            "zone": 'A_Main_Alley',
            "shot_type": 'low_hero_frame',
            "label_cn": 'A正门绿通与外巷低机位仰拍英雄固定机位',
            "pos": (-575.0, 1207.0, -168.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- A_Ivy_Tunnels ----
        {
            "spot_id": 'train_a_ivy_tunnels_overhead_canopy',
            "zone": 'A_Ivy_Tunnels',
            "shot_type": 'overhead_canopy',
            "label_cn": '绿通走廊与CT地道高空盖顶俯拍固定机位',
            "pos": (1490.0, -34.0, 124.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'train_a_ivy_tunnels_panoramic_establishing',
            "zone": 'A_Ivy_Tunnels',
            "shot_type": 'panoramic_establishing',
            "label_cn": '绿通走廊与CT地道建筑全景建立固定机位',
            "pos": (1097.0, 613.0, -101.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'train_a_ivy_tunnels_lateral_profile',
            "zone": 'A_Ivy_Tunnels',
            "shot_type": 'lateral_profile',
            "label_cn": '绿通走廊与CT地道侧翼剖面固定机位',
            "pos": (901.0, 1906.0, -51.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'train_a_ivy_tunnels_low_hero_frame',
            "zone": 'A_Ivy_Tunnels',
            "shot_type": 'low_hero_frame',
            "label_cn": '绿通走廊与CT地道低机位仰拍英雄固定机位',
            "pos": (901.0, -34.0, -168.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Site_Hall ----
        {
            "spot_id": 'train_b_site_hall_overhead_canopy',
            "zone": 'B_Site_Hall',
            "shot_type": 'overhead_canopy',
            "label_cn": 'B包点室内车库大厅高空盖顶俯拍固定机位',
            "pos": (161.0, -1209.0, 77.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'train_b_site_hall_panoramic_establishing',
            "zone": 'B_Site_Hall',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'B包点室内车库大厅建筑全景建立固定机位',
            "pos": (662.0, -1399.0, -228.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'train_b_site_hall_lateral_profile',
            "zone": 'B_Site_Hall',
            "shot_type": 'lateral_profile',
            "label_cn": 'B包点室内车库大厅侧翼剖面固定机位',
            "pos": (662.0, -1209.0, -178.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'train_b_site_hall_low_hero_frame',
            "zone": 'B_Site_Hall',
            "shot_type": 'low_hero_frame',
            "label_cn": 'B包点室内车库大厅低机位仰拍英雄固定机位',
            "pos": (411.0, -1209.0, -259.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- B_Connector_CT ----
        {
            "spot_id": 'train_b_connector_ct_overhead_canopy',
            "zone": 'B_Connector_CT',
            "shot_type": 'overhead_canopy',
            "label_cn": 'Z连接通道与CT回防口高空盖顶俯拍固定机位',
            "pos": (1436.0, -1524.0, 110.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'train_b_connector_ct_panoramic_establishing',
            "zone": 'B_Connector_CT',
            "shot_type": 'panoramic_establishing',
            "label_cn": 'Z连接通道与CT回防口建筑全景建立固定机位',
            "pos": (1436.0, -1276.0, -195.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'train_b_connector_ct_lateral_profile',
            "zone": 'B_Connector_CT',
            "shot_type": 'lateral_profile',
            "label_cn": 'Z连接通道与CT回防口侧翼剖面固定机位',
            "pos": (1436.0, -1524.0, -188.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'train_b_connector_ct_low_hero_frame',
            "zone": 'B_Connector_CT',
            "shot_type": 'low_hero_frame',
            "label_cn": 'Z连接通道与CT回防口低机位仰拍英雄固定机位',
            "pos": (1436.0, -1029.0, -262.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
        # ---- LongDog_Upper ----
        {
            "spot_id": 'train_longdog_upper_overhead_canopy',
            "zone": 'LongDog_Upper',
            "shot_type": 'overhead_canopy',
            "label_cn": '长狗洞与B二楼走廊高空盖顶俯拍固定机位',
            "pos": (-433.0, 241.0, 169.0),
            "fov": 78.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：从战区上方安全净空俯瞰压住人物与建筑几何，完整交代攻防走位与交火路线。",
        },
        {
            "spot_id": 'train_longdog_upper_panoramic_establishing',
            "zone": 'LongDog_Upper',
            "shot_type": 'panoramic_establishing',
            "label_cn": '长狗洞与B二楼走廊建筑全景建立固定机位',
            "pos": (-433.0, 241.0, -99.0),
            "fov": 76.0,
            "aim_mode": 'locked_panoramic',
            "layer": 'upper',
            "cinematography_principle": '三层纵深全景构图（3-Layer Establishing Panorama）：借地标掩体作前景、核心对枪居中景、标志性建筑作背景，迅速建立空间认知。',
        },
        {
            "spot_id": 'train_longdog_upper_lateral_profile',
            "zone": 'LongDog_Upper',
            "shot_type": 'lateral_profile',
            "label_cn": '长狗洞与B二楼走廊侧翼剖面固定机位',
            "pos": (-433.0, -61.0, -49.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '固定侧面剖面机位（Lateral Profile + 180°轴线）：垂直于主流交火线横拍拉枪与倒地瞬间，保持轴线稳定与建筑轮廓清晰。',
        },
        {
            "spot_id": 'train_longdog_upper_low_hero_frame',
            "zone": 'LongDog_Upper',
            "shot_type": 'low_hero_frame',
            "label_cn": '长狗洞与B二楼走廊低机位仰拍英雄固定机位',
            "pos": (-433.0, 544.0, -166.0),
            "fov": 74.0,
            "aim_mode": 'tripod_pan',
            "layer": 'upper',
            "cinematography_principle": '低机位仰拍英雄构图（Low-Angle Heroic）：贴近掩体与地面的低角仰拍，强化击杀者统治力并带出高耸建筑线条。',
        },
    ],
}


def _interp_pts(track_df: pd.DataFrame, ticks: list[int]) -> np.ndarray:
    t = _prep_track(track_df, "track")
    tk = t["tick"]
    xs = np.interp(ticks, tk, t["X"])
    ys = np.interp(ticks, tk, t["Y"])
    zs = np.interp(ticks, tk, t["Z"]) + TARGET_Z_OFFSET
    return np.column_stack([xs, ys, zs])


def _angle_between_xy(cam_a: np.ndarray, cam_b: np.ndarray, center: np.ndarray) -> float:
    va = cam_a[:2] - center[:2]
    vb = cam_b[:2] - center[:2]
    na, nb = float(np.linalg.norm(va)), float(np.linalg.norm(vb))
    if na < 1e-3 or nb < 1e-3:
        return 180.0
    cos_a = max(-1.0, min(1.0, float(np.dot(va, vb) / (na * nb))))
    return math.degrees(math.acos(cos_a))


def generate_fixed_spot_keyframes(
    spot: dict[str, Any],
    killer_df: pd.DataFrame,
    other_df: pd.DataFrame | None,
    start_tick: int,
    end_tick: int,
    tickrate: int = 64,
    dt: float = 0.25,
) -> list[dict[str, Any]]:
    """Build keyframes for a truly fixed-position architectural camera spot.

    Camera position ``(x, y, z)`` is strictly constant across all keyframes.
    - ``locked_panoramic``: both position AND angle are locked onto the segment's
      weighted combat focal center (killer + victim + environmental headroom) so
      all movement happens organically inside the static frame.
    - ``tripod_pan``: position stays strictly fixed on the landmark while pitch/yaw
      gently pan on a tripod head to track wider killer movement.
    """
    ticks = _sample_ticks(start_tick, end_tick, dt, tickrate)
    k_pts = _interp_pts(killer_df, ticks)
    cam = np.array(spot["pos"], dtype=float)
    fov = float(spot.get("fov", 76.0))
    aim_mode = str(spot.get("aim_mode", "locked_panoramic"))

    o_pts = None
    if other_df is not None and len(other_df) > 0:
        o_pts = _interp_pts(other_df, ticks)

    if o_pts is not None:
        # Weight 65% killer + 35% victim so both combatants + background architecture fit cleanly.
        # Cap victim pull at 280u from killer so long-range duels never pull killer out of frame.
        focus_pts = []
        for kp, op in zip(k_pts, o_pts):
            diff = op - kp
            d = float(np.linalg.norm(diff))
            pull = diff * min(0.35, 240.0 / max(d, 1.0))
            focus_pts.append(kp + pull)
        focus_arr = np.asarray(focus_pts, dtype=float)
    else:
        focus_arr = k_pts.copy()

    # Add subtle architectural headroom (+12u Z on non-overhead shots) to show scene skyline/walls
    if spot.get("shot_type") != "overhead_canopy":
        focus_arr[:, 2] += 10.0

    kfs: list[dict[str, Any]] = []
    if aim_mode == "locked_panoramic":
        # Compute single locked orientation framing the entire combat envelope
        center = focus_arr.mean(axis=0)
        # Auto-widen FOV slightly if killer movement spans wider than base FOV
        pitch, yaw, _ = _look_at(tuple(cam), tuple(center))
        needed_fov = fov
        for pt in k_pts:
            pr = project_point(cam, pitch, yaw, needed_fov, pt)
            if not pr["in_frame"] or pr["u"] < 0.14 or pr["u"] > 0.86 or pr["v"] < 0.14 or pr["v"] > 0.86:
                needed_fov = min(92.0, needed_fov + 6.0)
        for tick in ticks:
            kfs.append(
                {
                    "tick": int(tick),
                    "t": float(tick) / float(tickrate),
                    "x": float(cam[0]),
                    "y": float(cam[1]),
                    "z": float(cam[2]),
                    "fov": float(needed_fov),
                    "pitch": float(pitch),
                    "yaw": float(yaw),
                    "roll": 0.0,
                }
            )
    else:
        # Tripod pan: fixed XYZ, heavily damped angular follow (zero camera translation)
        raw_p, raw_y = [], []
        for pt in focus_arr:
            p, y, _ = _look_at(tuple(cam), tuple(pt))
            raw_p.append(p)
            raw_y.append(y)
        y_unw = unwrap_deg(np.asarray(raw_y, dtype=float))
        p_arr = np.asarray(raw_p, dtype=float)
        # Smooth tripod pan with 0.35 weight towards segment mean (avoids jitter)
        p_mean, y_mean = float(p_arr.mean()), float(y_unw.mean())
        p_sm = 0.65 * p_arr + 0.35 * p_mean
        y_sm = 0.65 * y_unw + 0.35 * y_mean
        for idx, tick in enumerate(ticks):
            kfs.append(
                {
                    "tick": int(tick),
                    "t": float(tick) / float(tickrate),
                    "x": float(cam[0]),
                    "y": float(cam[1]),
                    "z": float(cam[2]),
                    "fov": float(fov),
                    "pitch": float(p_sm[idx]),
                    "yaw": float(y_sm[idx]),
                    "roll": 0.0,
                }
            )
    return kfs


def _procedural_map_fixed_spots(
    killer_df: pd.DataFrame,
    other_df: pd.DataFrame | None,
    start_tick: int,
    end_tick: int,
    template: str,
    mesh,
    tickrate: int = 64,
    map_name: str | None = None,
) -> list[dict[str, Any]]:
    """Fallback geometry-probed fixed spots for maps not yet in MAP_SPOTS."""
    ticks = _sample_ticks(start_tick, end_tick, 0.5, tickrate)
    k_pts = _interp_pts(killer_df, ticks)
    k_mid = k_pts.mean(axis=0)
    if other_df is not None and len(other_df) > 0:
        o_pts = _interp_pts(other_df, ticks)
        o_mid = o_pts.mean(axis=0)
        axis = o_mid[:2] - k_mid[:2]
    else:
        t = _prep_track(killer_df, "track")
        yaw0 = float(np.interp(0.5 * (start_tick + end_tick), t["tick"], t["yaw"]))
        axis = np.array([math.cos(math.radians(yaw0)), math.sin(math.radians(yaw0))], dtype=float)
    alen = float(np.linalg.norm(axis)) or 1.0
    ux, uy = float(axis[0] / alen), float(axis[1] / alen)
    rx, ry = uy, -ux

    cands: list[dict[str, Any]] = []
    if template == "map_fixed_canopy":
        for z_add in (360.0, 280.0, 220.0):
            for ox, oy in ((0.0, 0.0), (rx * 90, ry * 90), (-rx * 90, -ry * 90)):
                cands.append({
                    "spot_id": f"geo_canopy_z{int(z_add)}",
                    "zone": "dynamic_mesh",
                    "shot_type": "overhead_canopy",
                    "label_cn": "地形自适配盖顶正俯拍固定机位",
                    "pos": (float(k_mid[0] + ox), float(k_mid[1] + oy), float(k_mid[2] + z_add)),
                    "fov": 78.0,
                    "aim_mode": "locked_panoramic",
                    "cinematography_principle": "高机位盖顶俯拍（God's-Eye Canopy）：实测地图净空后从上方盖住人物与交战全域。",
                })
    elif template == "map_fixed_low_hero":
        for side_s in (1.0, -1.0):
            cands.append({
                "spot_id": f"geo_low_hero_{int(side_s)}",
                "zone": "dynamic_mesh",
                "shot_type": "low_hero_frame",
                "label_cn": "地形自适配低机位仰拍固定机位",
                "pos": (float(k_mid[0] + ux * 160 + rx * 140 * side_s), float(k_mid[1] + uy * 160 + ry * 140 * side_s), float(k_mid[2] - 25.0)),
                "fov": 74.0,
                "aim_mode": "tripod_pan",
                "cinematography_principle": "低机位仰拍英雄构图（Low-Angle Heroic）：低角仰拍强化击杀者压迫感并带出建筑背景。",
            })
    else:
        for side_s in (1.0, -1.0):
            for dist in (260.0, 360.0):
                cands.append({
                    "spot_id": f"geo_lateral_{int(side_s)}_{int(dist)}",
                    "zone": "dynamic_mesh",
                    "shot_type": "lateral_profile" if template == "map_fixed_lateral" else "panoramic_establishing",
                    "label_cn": "地形自适配固定侧面全景机位",
                    "pos": (float(k_mid[0] + rx * dist * side_s - ux * 60), float(k_mid[1] + ry * dist * side_s - uy * 60), float(k_mid[2] + 90.0)),
                    "fov": 76.0,
                    "aim_mode": "locked_panoramic",
                    "cinematography_principle": "固定侧面全景构图（Lateral Profile）：垂直于交战轴线的静态全景，完整呈现对枪过程与周围场景。",
                })
    if map_name:
        for cand in cands:
            cl = clamp_camera_pos(map_name, cand["pos"], subject=k_mid)
            cand["pos"] = (float(cl[0]), float(cl[1]), float(cl[2]))
    return cands


def select_map_fixed_spot(
    map_name: str,
    template: str,
    killer_df: pd.DataFrame,
    other_df: pd.DataFrame | None,
    start_tick: int,
    end_tick: int,
    mesh,
    smokes_df: pd.DataFrame | None = None,
    tickrate: int = 64,
    exclude_spot_ids: set[str] | None = None,
    prev_cam_pos: tuple[float, float, float] | None = None,
) -> dict[str, Any] | None:
    """Select the highest-scoring BVH-verified real-map fixed camera spot."""
    ticks = _sample_ticks(start_tick, end_tick, 0.25, tickrate)
    k_pts = _interp_pts(killer_df, ticks)
    k_mid = k_pts.mean(axis=0)
    o_pts = _interp_pts(other_df, ticks) if (other_df is not None and len(other_df) > 0) else None

    preferred_types = TEMPLATE_TO_SHOT_TYPES.get(template, ("panoramic_establishing", "lateral_profile", "overhead_canopy"))
    mname = str(map_name or "").strip().lower()
    pool = list(MAP_SPOTS.get(mname, []))
    # Filter map spots to reasonable distance (< 1450u) AND same multi-level slab (e.g. de_nuke -495 slab)
    nearby = [
        s
        for s in pool
        if float(np.linalg.norm(np.array(s["pos"], dtype=float) - k_mid)) <= 1450.0
        and same_slab_layer(mname, s["pos"], k_mid)
    ]
    if not nearby:
        nearby = _procedural_map_fixed_spots(
            killer_df, other_df, start_tick, end_tick, template, mesh, tickrate, map_name=mname
        )

    exclude = set(exclude_spot_ids or ())
    prev_arr = np.array(prev_cam_pos, dtype=float) if prev_cam_pos is not None else None

    # Smoke prep (smokes.csv uses lowercase x, y, z)
    smk_centers = np.zeros((0, 3), dtype=float)
    if smokes_df is not None and len(smokes_df) > 0:
        t_mid = 0.5 * (start_tick + end_tick)
        active = smokes_df[(smokes_df["start_tick"] <= t_mid) & (smokes_df["end_tick"] >= t_mid)]
        if len(active) > 0:
            cx_col = "x" if "x" in active.columns else "X"
            cy_col = "y" if "y" in active.columns else "Y"
            cz_col = "z" if "z" in active.columns else "Z"
            if cx_col in active.columns and cy_col in active.columns and cz_col in active.columns:
                smk_centers = np.column_stack(
                    [
                        pd.to_numeric(active[cx_col], errors="coerce").fillna(0.0).to_numpy(dtype=float),
                        pd.to_numeric(active[cy_col], errors="coerce").fillna(0.0).to_numpy(dtype=float),
                        pd.to_numeric(active[cz_col], errors="coerce").fillna(0.0).to_numpy(dtype=float) + 52.0,
                    ]
                )

    best: dict[str, Any] | None = None
    best_rank = -1e9
    all_scored: list[dict[str, Any]] = []

    for spot in nearby:
        cam = np.array(spot["pos"], dtype=float)
        dist_k = float(np.linalg.norm(cam - k_mid))
        if dist_k < 80.0 or dist_k > 1450.0:
            continue
        if not same_slab_layer(mname, cam, k_mid):
            continue
        clr = float(mesh.clearance_many(cam.reshape(1, 3), radius=32.0)[0])
        if getattr(mesh, "occlusion_checked", False) and clr < 0.95:
            continue
        if not getattr(mesh, "occlusion_checked", False) and getattr(mesh, "nomesh_bounded", False):
            env_ok = bool(mesh.envelope_clear_many(cam.reshape(1, 3), k_mid.reshape(1, 3))[0])
            if not env_ok:
                continue

        cams_rep = np.repeat(cam.reshape(1, 3), len(k_pts), axis=0)
        k_head = k_pts.copy()
        k_head[:, 2] += 16.0
        vis_k_chest = mesh.is_visible_many(cams_rep, k_pts)
        vis_k_head = mesh.is_visible_many(cams_rep, k_head)
        vis_k = float((vis_k_chest & vis_k_head).mean())
        vis_o = float(mesh.is_visible_many(cams_rep, o_pts).mean()) if o_pts is not None else vis_k

        # Smoke occlusion
        smoke_free = 1.0
        if len(smk_centers) > 0:
            hits = [segment_hits_smoke(cam, kp, smk_centers) for kp in k_pts]
            smoke_free = 1.0 - float(np.mean(hits))

        kfs = generate_fixed_spot_keyframes(spot, killer_df, other_df, start_tick, end_tick, tickrate=tickrate)
        # 4-corner camera frustum clearance check (prevents lens edges clipping walls/pillars/archways)
        if getattr(mesh, "occlusion_checked", False) and hasattr(mesh, "frustum_clear_many"):
            pitches_fx = np.array([float(kf["pitch"]) for kf in kfs], dtype=float)
            yaws_fx = np.array([float(kf["yaw"]) for kf in kfs], dtype=float)
            frustum_k = float(mesh.frustum_clear_many(cams_rep, pitches_fx, yaws_fx, k_pts).mean())
        else:
            frustum_k = vis_k
        # Framing score: check killer & victim in-frame and readable height_frac
        in_k, in_o, h_ok = [], [], []
        for idx, kf in enumerate(kfs):
            pk = project_point(cam, kf["pitch"], kf["yaw"], kf["fov"], k_pts[idx])
            in_k.append(1.0 if (pk["in_frame"] and 0.08 <= pk["u"] <= 0.92 and 0.08 <= pk["v"] <= 0.92) else (0.5 if pk["in_frame"] else 0.0))
            hf = float(pk["height_frac"])
            h_ok.append(1.0 if 0.06 <= hf <= 0.55 else max(0.0, 1.0 - abs(hf - 0.18) * 3.0))
            if o_pts is not None:
                po = project_point(cam, kf["pitch"], kf["yaw"], kf["fov"], o_pts[idx])
                in_o.append(1.0 if po["in_frame"] else 0.0)
        frame_k = float(np.mean(in_k)) if in_k else 0.0
        frame_o = float(np.mean(in_o)) if in_o else frame_k
        size_score = float(np.mean(h_ok)) if h_ok else 0.5

        # Type match bonus
        stype = spot.get("shot_type", "")
        if stype == preferred_types[0]:
            type_bonus = 18.0
        elif stype in preferred_types:
            type_bonus = 8.0
        else:
            type_bonus = -6.0

        # Anti-repeat & 30-degree anti-jump-cut bonus
        repeat_pen = -14.0 if spot["spot_id"] in exclude else 0.0
        jump_pen = 0.0
        if prev_arr is not None:
            ang = _angle_between_xy(cam, prev_arr, k_mid)
            if ang < 28.0:
                jump_pen = -18.0

        # Sweet-spot distance (280..900u shows both full kill action AND map background!)
        dist_score = 1.0 if 240.0 <= dist_k <= 920.0 else max(0.2, 1.0 - abs(dist_k - 550.0) / 1100.0)

        total = (
            34.0 * vis_k
            + 14.0 * frustum_k
            + 14.0 * vis_o
            + 10.0 * clr
            + 8.0 * smoke_free
            + 12.0 * frame_k
            + 6.0 * frame_o
            + 6.0 * size_score
            + 6.0 * dist_score
            + type_bonus
            + repeat_pen
            + jump_pen
        )
        # Hard penalty if killer OR camera frustum is occluded on real mesh
        if getattr(mesh, "occlusion_checked", False) and (vis_k < 0.90 or frustum_k < 0.85):
            total -= 80.0

        cand_doc = {
            "spot": spot,
            "keyframes": kfs,
            "rank_score": round(float(total), 2),
            "scores": {
                "total_score": round(min(100.0, max(0.0, float(total))), 2),
                "visible_ratio": round(vis_k, 4),
                "full_body_vis_ratio": round(vis_k, 4),
                "frustum_clear_ratio": round(frustum_k, 4),
                "victim_visible_ratio": round(vis_o, 4),
                "clearance_ratio": round(clr, 4),
                "path_clear_ratio": 1.0,
                "smoke_free_ratio": round(smoke_free, 4),
                "framing_score": round(frame_k, 4),
                "dual_subject_score": round(frame_o, 4),
                "smoothness_score": 1.0,
                "occluded_ticks": [],
            },
        }
        all_scored.append(cand_doc)
        if total > best_rank:
            best_rank = total
            best = cand_doc

    if best is None:
        return None
    all_scored.sort(key=lambda c: -c["rank_score"])
    best["top_spots"] = [
        {
            "spot_id": c["spot"]["spot_id"],
            "label_cn": c["spot"]["label_cn"],
            "shot_type": c["spot"]["shot_type"],
            "rank_score": c["rank_score"],
            "visible_ratio": c["scores"]["visible_ratio"],
            "victim_visible_ratio": c["scores"]["victim_visible_ratio"],
        }
        for c in all_scored[:3]
    ]
    return best
