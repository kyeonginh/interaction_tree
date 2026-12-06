"""One world-space deposition pattern shared by every view and purchase level."""
import bpy


def snow_control():
    group = bpy.data.node_groups.new('구매 누적에 따른 적설', 'ShaderNodeTree')
    group.interface.new_socket(name='Amount', in_out='OUTPUT', socket_type='NodeSocketFloat')
    output = group.nodes.new('NodeGroupOutput')
    value = group.nodes.new('ShaderNodeValue')
    group.links.new(value.outputs[0], output.inputs[0])
    return group, value.outputs[0]


def add_snow(mat, control, snow_color, start, strength):
    tree = mat.node_tree
    new = tree.nodes.new
    link = tree.links.new
    shader = tree.nodes['Principled BSDF']
    mix = new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = shader.inputs['Base Color'].default_value[:]
    # The swatch is a lit cream highlight. Leave headroom in diffuse albedo
    # so the sunlight does not clip both roof pitches to the same white.
    mix.inputs[2].default_value = [channel*.77 for channel in snow_color[:3]] + [1]
    link(mix.outputs[0], shader.inputs['Base Color'])

    def calc(operation, a, b, clamp=False):
        node = new('ShaderNodeMath')
        node.operation = operation
        node.use_clamp = clamp
        for i, v in enumerate((a,b)):
            if isinstance(v,(int,float)):
                node.inputs[i].default_value = v
            else:
                link(v,node.inputs[i])
        return node.outputs[0]

    geometry = new('ShaderNodeNewGeometry')
    split = new('ShaderNodeSeparateXYZ')
    link(geometry.outputs['Normal'], split.inputs[0])
    upward = calc('MULTIPLY', calc('SUBTRACT',split.outputs['Z'],.22), 2.4, True)
    noise = new('ShaderNodeTexNoise')
    link(geometry.outputs['Position'], noise.inputs['Vector'])
    noise.inputs['Scale'].default_value = 2.8
    noise.inputs['Detail'].default_value = 2.5
    level = new('ShaderNodeGroup')
    level.node_tree = control
    # Decreasing a fixed threshold grows the existing patches, including across tile seams.
    threshold = calc('ADD',calc('MULTIPLY',noise.outputs['Fac'],.90), start)
    coverage = calc('MULTIPLY',calc('SUBTRACT',level.outputs[0],threshold), 5.5, True)
    link(calc('MULTIPLY',calc('MULTIPLY',coverage,upward),strength), mix.inputs[0])
