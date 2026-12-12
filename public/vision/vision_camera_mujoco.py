import mujoco

XML = """<mujoco><visual><global offwidth="640" offheight="480"/></visual>
<worldbody><light pos="0 0 3"/>
 <geom type="plane" size="2 2 .1"/><geom type="box" pos=".6 0 .1" size=".1 .1 .1"/>
 <body name="head" pos="0 0 .35"><freejoint/><geom type="sphere" size=".04" mass=".1"/>
  <camera name="head_cam" pos=".04 0 0" xyaxes="0 -1 0 0 0 1" fovy="58" resolution="640 480"/>
 </body></worldbody></mujoco>"""
m = mujoco.MjModel.from_xml_string(XML); d = mujoco.MjData(m); mujoco.mj_forward(m, d)
r = mujoco.Renderer(m, height=480, width=640)
r.update_scene(d, camera="head_cam"); rgb = r.render()
r.enable_depth_rendering(); r.update_scene(d, camera="head_cam"); depth = r.render()
r.disable_depth_rendering()
r.enable_segmentation_rendering(); r.update_scene(d, camera="head_cam"); seg = r.render()
r.disable_segmentation_rendering(); r.close()

print("mujoco", mujoco.__version__)
print("rgb", rgb.shape, rgb.dtype)
print("depth", depth.shape, depth.dtype, "min", round(float(depth.min()), 2), "max", round(float(depth.max()), 1))
print("seg", seg.shape, seg.dtype, "ids", sorted(set(seg[..., 0].ravel().tolist())), "types", sorted(set(seg[..., 1].ravel().tolist())))
