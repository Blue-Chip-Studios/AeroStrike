# Ad creatives v3 (Dec 2026), 1920x1080. Globals expected: ART_DIR, SAMPLES, PCT, KIND, OUT
#   KIND = "hornet"   yellow Hornet Mako with the Phoenix fire trail over a golden cloud sea (new cosmetics, pops in a feed)
#   KIND = "lockon"   chase view behind the hero, enemy ahead breaking with flares (HUD lock box drawn in post, adtext.py)
#   KIND = "catapult" low deck-level shot of a jet on the catapult, burners lit, steam, sunset
# The lone-jet-over-clouds ad had the best cost per play ($0.039) and the carrier ad the best click-to-play (26%),
# so these keep one clear hero, a clean sky and room on the left for the logo + one line of text.
import bpy, math, random, json
from mathutils import Vector, Euler
exec(open(ART_DIR + r"\thumbkit.py", encoding="utf-8").read())
exec(open(ART_DIR + r"\thumbkit2.py", encoding="utf-8").read())

PAINTS2["Hornet"] = dict(body='#ffc21a', accent='#141418', intake='#141418', panel=0.05)
PAINTS2["Nightshade"] = dict(body='#3a1460', accent='#7dff5a', intake='#1a0a2c', panel=0.05)


def fire_trail(sc, points, radius=0.9, name="Phoenix", strength=2.6):
    """Glowing gold -> orange -> red ribbon (emissive, fades towards the end)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    n = len(points)
    for i, p in enumerate(points):
        bp = sp.bezier_points[i]; bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
        bp.radius = 0.35 + (i / max(1, n - 1)) * 2.2
    cu.bevel_depth = radius; cu.bevel_resolution = 6; cu.resolution_u = 32; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); link(o, sc)
    m = bpy.data.materials.new(name + "M"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dist = nt.nodes.new("ShaderNodeVectorMath"); dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = tuple(points[0])
    nt.links.new(geo.outputs["Position"], dist.inputs[0])
    span = max((Vector(points[-1]) - Vector(points[0])).length, 1.0)
    norm = nt.nodes.new("ShaderNodeMapRange"); norm.inputs[1].default_value = 0.0; norm.inputs[2].default_value = span
    nt.links.new(dist.outputs["Value"], norm.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*hexc('#ffd86a'), 1)
    e[1].position = 1.0; e[1].color = (*hexc('#c0100a'), 1)
    e.new(0.22).color = (*hexc('#ff9a14'), 1)
    e.new(0.5).color = (*hexc('#ff3c10'), 1)
    nt.links.new(norm.outputs[0], ramp.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[1].default_value = strength
    nt.links.new(ramp.outputs[0], em.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    fade = nt.nodes.new("ShaderNodeMapRange"); fade.inputs[1].default_value = 0.7; fade.inputs[2].default_value = 1.0
    nt.links.new(norm.outputs[0], fade.inputs[0])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.35
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = 'MAXIMUM'
    nt.links.new(fade.outputs[0], mx.inputs[0]); nt.links.new(lw.outputs["Fresnel"], mx.inputs[1])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mx.outputs[0], mix.inputs[0]); nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    cu.materials.append(m)
    o.visible_shadow = False
    return o


def place(jet, paint, loc, rot, name, flame_len=9):
    j = jet2(jet, sc, paint, name)
    j.location = loc
    j.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")
    if "Mako" in jet:
        flame2(j, (0.72, 14.8, 0.3), length=flame_len, radius=0.55); flame2(j, (-0.72, 14.8, 0.3), length=flame_len, radius=0.55)
    else:
        flame2(j, (0, 14.6, 0.35), length=flame_len * 0.8, radius=0.6)
    bpy.context.view_layer.update()
    return j


def tail_trail(j, name, bend=Vector((0, 0, 0)), length=120, radius=0.8):
    mw = j.matrix_world
    start = mw @ Vector((0, 17, 0.3))
    back = (mw.to_3x3() @ Vector((0, 1, 0))).normalized()
    pts = [start + back * (length * f) + bend * (f * f) for f in (0, 0.12, 0.35, 0.65, 1.0)]
    return fire_trail(sc, pts, radius=radius, name=name)


sc = scene2("AD_" + KIND, 1920, 1080, samples=SAMPLES)
sc.render.resolution_percentage = PCT
meta = {}

if KIND == "hornet":
    cam = camera(sc, (0, 0, 0), (0, 100, -4), lens=40, roll=math.radians(-6))
    sky2(sc, sun_elev=6.0, sun_rot=-28.0, strength=1.0, altitude=1500, aerosol=1.6, ozone=3.0, sun_strength=5.0)
    cloud_sea(sc, z_bottom=-520, thickness=300, coverage=0.58, density=0.03, seed=17.0)
    ocean2(sc, z=-1600)
    hero = place("EXPORT_Jet_MakoSR9", "Hornet", (14, 76, -2.0), (-8, -42, -30), "Hornet")
    tail_trail(hero, "Phoenix", bend=Vector((-30, 0, -22)), length=60, radius=0.9)
    area(sc, (-30, 20, 16), (14, 76, -2), energy=20000, size=30, color='#dfe8ff', name="Fill")
    area(sc, (40, 104, 26), (14, 76, -2), energy=40000, size=20, color='#ffb070', name="Rim")
    pl = bpy.data.lights.new("FireGlow", 'POINT'); pl.energy = 30000; pl.color = hexc('#ff7a2a'); pl.shadow_soft_size = 8
    lo = bpy.data.objects.new("FireGlow", pl); lo.location = hero.matrix_world @ Vector((0, 30, 0)); link(lo, sc)
    # a dark bandit far ahead so it reads as a fight, not a showroom
    place("EXPORT_ViperIX", "Night", (-10, 720, 70), (-6, 40, 30), "Bandit", flame_len=6)

elif KIND == "lockon":
    # chase camera just above and behind the hero; the enemy ahead-left is the lock target
    HERO = Vector((4.5, 48, -9.0))
    cam = camera(sc, (0, 0, 0), (-3, 100, -1), lens=38, roll=math.radians(-4))
    sky2(sc, sun_elev=9.0, sun_rot=-150.0, strength=1.0, altitude=1800, aerosol=1.3, ozone=3.0, sun_strength=5.0)
    cloud_sea(sc, z_bottom=-600, thickness=320, coverage=0.55, density=0.03, seed=23.0)
    ocean2(sc, z=-1700)
    hero = place("EXPORT_Jet_MakoSR9", "Mako", HERO, (-4, 0, 166), "Hero", flame_len=10)  # facing away (+Y)
    area(sc, (-10, -10, 20), HERO, energy=14000, size=30, color='#dfe8ff', name="Fill")
    EN = Vector((-38, 300, 22))
    en = place("EXPORT_ViperIX", "Night", EN, (8, 0, 218), "Enemy", flame_len=7)
    area(sc, (-20, 250, 60), EN, energy=60000, size=40, color='#ffd2a0', name="EnFill")
    fl = emission_mat("Flare", hexc('#fff0c0'), 80)
    for i, off in enumerate([(4, -16, -5), (9, -22, -10), (2, -24, -13), (12, -30, -17)]):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.9 - i * 0.08)
        s = bpy.context.active_object
        for cc in list(s.users_collection): cc.objects.unlink(s)
        sc.collection.objects.link(s)
        s.location = EN + Vector(off); s.data.materials.append(fl); s.visible_shadow = False
        contrail(sc, [EN + Vector((0, -8, 0)), EN + Vector(off)], radius=0.35, name=f"FlTr{i}", alpha=0.45, grow=1.5)
    # tracers from the hero's gun towards the enemy
    muzzle = hero.matrix_world @ Vector((0, -15, 0.2))
    tracer(sc, muzzle, EN + Vector((3, -4, -2)), n=7, length=9.0, radius=0.2)
    # far wingman + a kill on the horizon for scale
    place("EXPORT_ViperIX", "Viper", (70, 260, 10), (4, 0, 160), "Wing", flame_len=6)
    fireball2(sc, (160, 900, 60), size=22, name="Boom1", seed=5)
    # where the lock box goes (normalised screen coords, y down) for the post pass
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    pts = [world_to_camera_view(sc, cam, en.matrix_world @ Vector(v)) for v in ((6, 0, 0), (-6, 0, 0), (0, 8, 0), (0, -8, 0), (0, 0, 2.5), (0, 0, -2.5))]
    xs = [p.x for p in pts]; ys = [1 - p.y for p in pts]
    meta["lock"] = [min(xs), min(ys), max(xs), max(ys)]

elif KIND == "launch":
    # rear three-quarter at deck level: burners glowing at the camera, jet lifting off the bow into the sun,
    # steam boiling off the catapult track behind it, a second jet waiting on the other catapult
    DECK = 26.2
    SUN_R = globals().get("SUN_R", 0.0)
    CJ = Vector((-8.5, -150, DECK + 5.0))
    cam = camera(sc, (7, -104, DECK + 2.2), (-9, -160, DECK + 8.0), lens=38, roll=math.radians(-3))
    sky2(sc, sun_elev=3.0, sun_rot=SUN_R, strength=1.0, altitude=200, aerosol=2.2, ozone=3.0, sun_strength=6.0, sun_color='#ffb070')
    ocean_waves(sc, z=0.0, size=500, repeat=6, wave_scale=1.4)
    ocean2(sc, z=-1.0, size=200000, color='#06223a')
    car = jet2("EXPORT_Carrier", sc, "Navy", "Carrier"); car.location = (0, 0, 0)
    lj = jet2("EXPORT_Jet_MakoSR9", sc, "Mako", "LaunchJet"); lj.location = CJ
    lj.rotation_euler = Euler((math.radians(-9), 0, math.radians(4)), "XYZ")
    flame2(lj, (0.72, 14.8, 0.3), length=9, radius=0.8, strength=220, light=40000)
    flame2(lj, (-0.72, 14.8, 0.3), length=9, radius=0.8, strength=220, light=40000)
    area(sc, (20, -120, DECK + 25), CJ, energy=22000, size=24, color='#c8d8ff', name="Fill")
    random.seed(5)
    # steam trail along the catapult track behind the jet (towards the camera)
    for i in range(7):
        p = Vector((-8.5 + random.uniform(-1.2, 1.2), -136 + i * 3.5, DECK + 0.6 + random.uniform(0, 0.8)))
        cloud_puff(sc, p, radius=1.4 + i * 0.3, density=0.18, seed=i + 7, name=f"Steam{i}", squash=0.45)
    # second jet on the waist catapult, burners lit, waiting its turn
    wj = jet2("EXPORT_ViperIX", sc, "Viper", "WaitJet"); wj.location = (14, -60, DECK + 2.4)
    wj.rotation_euler = Euler((0, 0, math.radians(-6)), "XYZ")
    flame2(wj, (0, 14.6, 0.35), length=8, radius=0.65, light=9000)
    # the wingman already climbing out ahead
    place("EXPORT_ViperIX", "Viper", (-40, -460, 120), (-20, 0, 8), "Away", flame_len=8)

else:  # catapult
    DECK = 26.2
    CJ = Vector((-8.5, -96, DECK + 1.9))
    cam = camera(sc, (6, -126, DECK + 2.2), (-12.5, -97, DECK + 5.5), lens=26, roll=math.radians(3))
    sky2(sc, sun_elev=4.0, sun_rot=150.0, strength=1.0, altitude=200, aerosol=1.8, ozone=3.0, sun_strength=5.0)
    ocean_waves(sc, z=0.0, size=500, repeat=6, wave_scale=1.4)
    ocean2(sc, z=-1.0, size=200000, color='#06223a')
    car = jet2("EXPORT_Carrier", sc, "Navy", "Carrier"); car.location = (0, 0, 0)
    cj = jet2("EXPORT_Jet_MakoSR9", sc, "Mako", "CatJet"); cj.location = CJ
    flame2(cj, (0.72, 14.8, 0.3), length=11, radius=0.65, light=12000); flame2(cj, (-0.72, 14.8, 0.3), length=11, radius=0.65, light=12000)
    area(sc, (-30, -120, DECK + 20), CJ, energy=18000, size=24, color='#c8d8ff', name="CatFill")
    area(sc, (20, -140, DECK + 10), CJ, energy=26000, size=20, color='#ffb070', name="Rim")
    random.seed(11)
    for i in range(9):
        p = CJ + Vector((random.uniform(-2.5, 2.5), -6 - i * 6.0, -1.8))
        cloud_puff(sc, p, radius=2.0 + i * 0.45, density=0.28, seed=i + 3, name=f"Steam{i}", squash=0.45)
    # a jet already climbing away in the distance
    place("EXPORT_ViperIX", "Viper", (-30, -520, 140), (-18, 0, 10), "Away", flame_len=7)

render(sc, ART_DIR + OUT)
if meta:
    json.dump(meta, open((ART_DIR + OUT).rsplit(".", 1)[0] + ".json", "w"))
