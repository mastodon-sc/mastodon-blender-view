###
# #%L
# A Mastodon plugin data allows to show the embryo in Blender.
# %%
# Copyright (C) 2022 - 2025 Matthias Arzt
# %%
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
# 
# 1. Redistributions of source code must retain the above copyright notice,
#    this list of conditions and the following disclaimer.
# 2. Redistributions in binary form must reproduce the above copyright notice,
#    this list of conditions and the following disclaimer in the documentation
#    and/or other materials provided with the distribution.
# 
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDERS OR CONTRIBUTORS BE
# LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.
# #L%
###
import os
import bpy
import pandas as pd
import csv
import numpy as np
from collections import defaultdict
from mathutils import Matrix


COVARIANCE_COLUMNS = ['cxx', 'cxy', 'cxz', 'cyy', 'cyz', 'czz']

filename = os.environ['MASTODON_BLENDER_CSV_FILE']
tag_set = os.environ['MASTODON_BLENDER_TAG_SET']


def read_csv(filename):
    dtype = defaultdict(lambda: str, {'id':int, 'label':str, 'timepoint': int, 'x': float, 'y': float, 'z': float, 'radius': float, 'parent_id': float})
    dtype.update({c: float for c in COVARIANCE_COLUMNS})
    return pd.read_csv(filename, sep=",", skipinitialspace=True, quoting=csv.QUOTE_ALL, dtype=dtype)


def add_mesh(name, vertices, edges=[], faces=[],  collection_name="Collection"):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, edges, faces)
    obj = bpy.data.objects.new(mesh.name, mesh)
    bring_object_to_scene(obj, collection_name)
    obj.modifiers.new(name='geometry nodes modifier', type='NODES')
    obj.modifiers['geometry nodes modifier'].node_group = bpy.data.node_groups['show spheres and tracks']
    return mesh


def bring_object_to_scene(object, collection_name="Collection"):
    col = bpy.data.collections[collection_name]
    col.objects.link(object)
    bpy.context.view_layer.objects.active = object


def normalize(df):
    xyz = df[['x','y','z']]
    radius = df['radius']
    xyz = xyz - xyz.mean()
    variance = (xyz**2).sum().sum() / len(xyz)
    factor = 1 / ( variance ** 0.5 )
    xyz = xyz * factor
    radius = radius * factor
    df[['x','y','z']] = xyz
    df['radius'] = radius
    return factor


def compute_ellipsoids(df, factor):
    """
    Converts the covariance matrices exported by Mastodon into semi-axis
    lengths and rotations (quaternions w, x, y, z). The eigenvalues of the
    covariance matrix are the squared semi-axes of the spot ellipsoid, the
    eigenvectors are the directions of its axes.
    """
    c = df[COVARIANCE_COLUMNS].to_numpy(dtype=float) * factor ** 2
    cov = np.stack([c[:, [0, 1, 2]], c[:, [1, 3, 4]], c[:, [2, 4, 5]]], axis=1)
    eigenvalues, eigenvectors = np.linalg.eigh(cov)
    # make every eigenvector matrix a proper rotation (determinant +1)
    eigenvectors[np.linalg.det(eigenvectors) < 0, :, 0] *= -1
    axes = np.sqrt(np.clip(eigenvalues, 0, None))
    quaternions = np.array([Matrix(m.tolist()).to_quaternion()[:] for m in eigenvectors])
    return axes, quaternions


def enable_ellipsoids_in_node_groups():
    """
    Modifies the 'spheres' node group (if not done already) such that every
    sphere instance is additionally stretched by the point attribute
    'ellipsoid_shape' (semi-axes divided by the bounding sphere radius) and
    rotated by the point attribute 'orientation'. The existing scaling of the
    template (radius, radius factor, fixed size, Scale Instances, ...) is kept
    as it is, therefore this works with the default template as well as with
    custom templates. A new modifier input 'Show ellipsoids' switches back to
    spheres.
    """
    spheres = bpy.data.node_groups.get('spheres')
    top = bpy.data.node_groups.get('show spheres and tracks')
    if spheres is None or top is None:
        print("Mastodon: node groups 'spheres' / 'show spheres and tracks' not found, ellipsoids not enabled.")
        return
    if 'ellipsoid shape' in spheres.nodes:
        return  # already done
    instance = next((n for n in spheres.nodes if n.bl_idname == 'GeometryNodeInstanceOnPoints'), None)
    top_input = next((n for n in top.nodes if n.bl_idname == 'NodeGroupInput'), None)
    group_node = next((n for n in top.nodes if n.bl_idname == 'GeometryNodeGroup' and n.node_tree == spheres), None)
    if instance is None or top_input is None or group_node is None:
        print("Mastodon: unexpected node group layout, ellipsoids not enabled.")
        return
    if instance.inputs['Rotation'].is_linked:
        print("Mastodon: 'Instance on Points' rotation is already in use, ellipsoids not enabled.")
        return
    nodes, links = spheres.nodes, spheres.links

    # new input 'Show ellipsoids' in the 'spheres' group and in the top level group (modifier panel)
    spheres_socket = spheres.interface.new_socket('Show ellipsoids', in_out='INPUT', socket_type='NodeSocketBool')
    spheres_socket.default_value = True
    top_socket = top.interface.new_socket('Show ellipsoids', in_out='INPUT', socket_type='NodeSocketBool')
    top_socket.default_value = True
    top.links.new(top_input.outputs[top_socket.identifier], group_node.inputs[spheres_socket.identifier])
    group_input = nodes.new('NodeGroupInput')

    shape = nodes.new('GeometryNodeInputNamedAttribute')
    shape.name = shape.label = 'ellipsoid shape'
    shape.data_type = 'FLOAT_VECTOR'
    shape.inputs['Name'].default_value = 'ellipsoid_shape'
    orientation = nodes.new('GeometryNodeInputNamedAttribute')
    orientation.name = orientation.label = 'ellipsoid orientation'
    orientation.data_type = 'QUATERNION'
    orientation.inputs['Name'].default_value = 'orientation'

    use_ellipsoids = nodes.new('FunctionNodeBooleanMath')
    use_ellipsoids.operation = 'AND'
    links.new(shape.outputs['Exists'], use_ellipsoids.inputs[0])
    links.new(group_input.outputs[spheres_socket.identifier], use_ellipsoids.inputs[1])

    shape_switch = nodes.new('GeometryNodeSwitch')
    shape_switch.input_type = 'VECTOR'
    shape_switch.inputs['False'].default_value = (1.0, 1.0, 1.0)
    links.new(use_ellipsoids.outputs[0], shape_switch.inputs['Switch'])
    links.new(shape.outputs['Attribute'], shape_switch.inputs['True'])

    rotation_switch = nodes.new('GeometryNodeSwitch')
    rotation_switch.input_type = 'ROTATION'
    links.new(use_ellipsoids.outputs[0], rotation_switch.inputs['Switch'])
    links.new(orientation.outputs['Attribute'], rotation_switch.inputs['True'])

    # new scale = existing scale (whatever the template uses) * ellipsoid shape
    scale_input = instance.inputs['Scale']
    scale = nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    if scale_input.is_linked:
        links.new(scale_input.links[0].from_socket, scale.inputs[0])
    else:
        scale.inputs[0].default_value = scale_input.default_value
    links.new(shape_switch.outputs[0], scale.inputs[1])
    links.new(scale.outputs['Vector'], scale_input)
    links.new(rotation_switch.outputs[0], instance.inputs['Rotation'])

    x, y = instance.location
    for i, node in enumerate([group_input, shape, orientation, use_ellipsoids, shape_switch, rotation_switch, scale]):
        node.location = (x - 1100 + 180 * i, y - 450 - 140 * (i % 2))


def colorStringToInt(s):
    default_color = 0xcccccc
    try:
        return int(s[1:], 16)
    except ValueError:
        return default_color


def convert_color(color_code):
    red = ((color_code >> 16) & 0xFF) / 255.0
    green = ((color_code >> 8) & 0xFF) / 255.0
    blue = (color_code & 0xFF) / 255.0
    return (red, green, blue)


def add_attribute(mesh, data, attribute_name, attribute_type='FLOAT', object_type='POINT'):
    mesh.attributes.new(attribute_name, attribute_type, object_type)
    mesh.attributes[attribute_name].data.foreach_set('value', data.values)


df = read_csv(filename)
factor = normalize(df)

# create a pandas series with the index of the dataframe as the key and the id as the value
id_to_index = df['id'].reset_index().set_index('id')['index']
df_edges = df[['parent_id','timepoint']].dropna(subset='parent_id').reset_index()
df_edges['parent_index'] = df_edges['parent_id'].astype(int).map(id_to_index)
edges = df_edges[['parent_index','index']].to_numpy()
vertices = df[['x', 'y', 'z']].to_numpy()
has_ellipsoids = all(c in df.columns for c in COVARIANCE_COLUMNS)
# the ellipsoids need the node group interface API, rotation sockets and the single-type Switch node (Blender >= 4.1)
if has_ellipsoids and bpy.app.version < (4, 1, 0):
    print("Mastodon: ellipsoids require Blender 4.1 or newer, spots are shown as spheres.")
    has_ellipsoids = False
if has_ellipsoids:
    # modify the node groups before the modifier is created, so that it picks up the new input
    enable_ellipsoids_in_node_groups()
mesh = add_mesh("mesh", vertices=vertices, edges=edges)

add_attribute(mesh, df['timepoint'], attribute_name='timepoint')
add_attribute(mesh, df['radius'], attribute_name='radius')
add_attribute(mesh, df_edges['timepoint'], attribute_name='target_timepoint', object_type='EDGE')

if has_ellipsoids:
    axes, quaternions = compute_ellipsoids(df, factor)
    mesh.attributes.new('axes', 'FLOAT_VECTOR', 'POINT')
    mesh.attributes['axes'].data.foreach_set('vector', axes.ravel())
    mesh.attributes.new('orientation', 'QUATERNION', 'POINT')
    mesh.attributes['orientation'].data.foreach_set('value', quaternions.ravel())
    # semi-axes relative to the bounding sphere radius (largest component = 1); templates scale by 'radius'
    radius = df['radius'].to_numpy(dtype=float)[:, None]
    shape = np.divide(axes, radius, out=np.ones_like(axes), where=radius > 0)
    mesh.attributes.new('ellipsoid_shape', 'FLOAT_VECTOR', 'POINT')
    mesh.attributes['ellipsoid_shape'].data.foreach_set('vector', shape.ravel())

if tag_set in df.columns:
    mesh.attributes.new('color_vector', 'FLOAT_VECTOR', 'POINT')
    # mesh.attributes['color_vector'].data.foreach_set('vector', df[tag_set].map(lambda x: convert_color(colorStringToInt(str(x)))))
    d2 = mesh.attributes['color_vector'].data
    for index, color_str in df[tag_set].items():
        d2[index].vector = convert_color(colorStringToInt(str(color_str)))
