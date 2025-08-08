"""
Scene Templates - Pre-built Scene Templates
==========================================

Pre-built scene templates for common use cases like rooms, studios, etc.
"""

import bpy
import bmesh
from mathutils import Vector
from typing import Dict, Any, Optional, List
import logging


class SceneTemplateManager:
    """Manages pre-built scene templates"""
    
    def __init__(self):
        self.templates = {
            'EMPTY_ROOM': self._create_empty_room,
            'STUDIO_LIGHTING': self._create_studio_lighting,
            'OUTDOOR_SCENE': self._create_outdoor_scene,
            'PRODUCT_SHOWCASE': self._create_product_showcase,
            'ARCHITECTURAL': self._create_architectural_setup
        }
        self.logger = logging.getLogger(__name__)
    
    def load_template(self, template_name: str, context, **kwargs) -> bool:
        """Load a scene template"""
        try:
            template_name = template_name.upper()
            
            if template_name not in self.templates:
                self.logger.error(f"Template '{template_name}' not found")
                return False
            
            # Clear scene if requested
            if kwargs.get('clear_scene', True):
                self._clear_scene_safe(context)
            
            # Load template
            template_func = self.templates[template_name]
            return template_func(context, **kwargs)
            
        except Exception as e:
            self.logger.error(f"Template loading failed: {e}")
            return False
    
    def get_available_templates(self) -> List[Dict[str, str]]:
        """Get list of available templates"""
        return [
            {'id': 'EMPTY_ROOM', 'name': 'Empty Room', 'description': 'Basic room with walls and floor'},
            {'id': 'STUDIO_LIGHTING', 'name': 'Studio Lighting', 'description': 'Photography studio setup'},
            {'id': 'OUTDOOR_SCENE', 'name': 'Outdoor Scene', 'description': 'Basic outdoor environment'},
            {'id': 'PRODUCT_SHOWCASE', 'name': 'Product Showcase', 'description': 'Product photography setup'},
            {'id': 'ARCHITECTURAL', 'name': 'Architectural', 'description': 'Architectural visualization setup'}
        ]
    
    def _clear_scene_safe(self, context):
        """Safely clear the scene"""
        try:
            # Select all objects
            bpy.ops.object.select_all(action='SELECT')
            # Delete all objects
            bpy.ops.object.delete(use_global=False)
        except Exception as e:
            self.logger.warning(f"Scene clear failed: {e}")
    
    def _create_empty_room(self, context, **kwargs) -> bool:
        """Create an empty room template"""
        try:
            room_size = kwargs.get('room_size', 10)
            wall_height = kwargs.get('wall_height', 3)
            
            # Create floor
            bpy.ops.mesh.primitive_plane_add(size=room_size, location=(0, 0, 0))
            floor = context.active_object
            floor.name = "Floor"
            
            # Create floor material
            floor_material = bpy.data.materials.new(name="Floor_Material")
            floor_material.use_nodes = True
            floor_material.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.8, 0.8, 0.8, 1.0)
            floor.data.materials.append(floor_material)
            
            # Create walls
            wall_thickness = 0.1
            half_size = room_size / 2
            
            # Back wall
            bpy.ops.mesh.primitive_cube_add(
                size=2, 
                location=(0, half_size, wall_height/2)
            )
            back_wall = context.active_object
            back_wall.name = "Back_Wall"
            back_wall.scale = (half_size, wall_thickness, wall_height/2)
            
            # Left wall
            bpy.ops.mesh.primitive_cube_add(
                size=2,
                location=(-half_size, 0, wall_height/2)
            )
            left_wall = context.active_object
            left_wall.name = "Left_Wall"
            left_wall.scale = (wall_thickness, half_size, wall_height/2)
            
            # Right wall
            bpy.ops.mesh.primitive_cube_add(
                size=2,
                location=(half_size, 0, wall_height/2)
            )
            right_wall = context.active_object
            right_wall.name = "Right_Wall"
            right_wall.scale = (wall_thickness, half_size, wall_height/2)
            
            # Create wall material
            wall_material = bpy.data.materials.new(name="Wall_Material")
            wall_material.use_nodes = True
            wall_material.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.9, 0.9, 0.9, 1.0)
            
            for wall in [back_wall, left_wall, right_wall]:
                wall.data.materials.append(wall_material)
            
            # Add basic lighting
            bpy.ops.object.light_add(type='AREA', location=(0, 0, wall_height - 0.5))
            light = context.active_object
            light.name = "Room_Light"
            light.data.energy = 100
            light.data.size = 2
            
            # Add camera
            bpy.ops.object.camera_add(location=(room_size * 0.7, -room_size * 0.7, wall_height * 0.6))
            camera = context.active_object
            camera.name = "Room_Camera"
            camera.rotation_euler = (1.1, 0, 0.785)
            context.scene.camera = camera
            
            self.logger.info(f"Created empty room template (size: {room_size})")
            return True
            
        except Exception as e:
            self.logger.error(f"Empty room creation failed: {e}")
            return False
    
    def _create_studio_lighting(self, context, **kwargs) -> bool:
        """Create studio lighting setup"""
        try:
            # Create backdrop
            backdrop_width = kwargs.get('backdrop_width', 8)
            backdrop_height = kwargs.get('backdrop_height', 6)
            
            # Curved backdrop
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=32,
                radius=backdrop_width/2,
                depth=backdrop_height,
                location=(0, backdrop_width/4, backdrop_height/2)
            )
            backdrop = context.active_object
            backdrop.name = "Studio_Backdrop"
            backdrop.rotation_euler = (1.5708, 0, 0)  # 90 degrees
            
            # Edit backdrop to create curve
            bpy.context.view_layer.objects.active = backdrop
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='DESELECT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(0, -1, 0), clear_inner=True)
            bpy.ops.object.mode_set(mode='OBJECT')
            
            # Create backdrop material
            backdrop_material = bpy.data.materials.new(name="Studio_Backdrop")
            backdrop_material.use_nodes = True
            backdrop_material.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (1, 1, 1, 1.0)
            backdrop.data.materials.append(backdrop_material)
            
            # Key light (main light)
            bpy.ops.object.light_add(type='AREA', location=(3, -3, 4))
            key_light = context.active_object
            key_light.name = "Key_Light"
            key_light.data.energy = 200
            key_light.data.size = 2
            key_light.rotation_euler = (0.5, 0, 0.785)
            
            # Fill light
            bpy.ops.object.light_add(type='AREA', location=(-2, -2, 2))
            fill_light = context.active_object
            fill_light.name = "Fill_Light"
            fill_light.data.energy = 80
            fill_light.data.size = 3
            fill_light.rotation_euler = (0.3, 0, -0.5)
            
            # Rim light
            bpy.ops.object.light_add(type='SPOT', location=(0, 4, 3))
            rim_light = context.active_object
            rim_light.name = "Rim_Light"
            rim_light.data.energy = 150
            rim_light.data.spot_size = 1.2
            rim_light.rotation_euler = (-1.0, 0, 0)
            
            # Camera setup
            bpy.ops.object.camera_add(location=(0, -6, 2))
            camera = context.active_object
            camera.name = "Studio_Camera"
            camera.rotation_euler = (1.4, 0, 0)
            camera.data.lens = 85  # Portrait lens
            context.scene.camera = camera
            
            # Ground plane
            bpy.ops.mesh.primitive_plane_add(size=backdrop_width*2, location=(0, 0, 0))
            ground = context.active_object
            ground.name = "Studio_Ground"
            ground.data.materials.append(backdrop_material)
            
            self.logger.info("Created studio lighting template")
            return True
            
        except Exception as e:
            self.logger.error(f"Studio lighting creation failed: {e}")
            return False
    
    def _create_outdoor_scene(self, context, **kwargs) -> bool:
        """Create outdoor scene template"""
        try:
            terrain_size = kwargs.get('terrain_size', 20)
            
            # Create terrain
            bpy.ops.mesh.primitive_plane_add(size=terrain_size, location=(0, 0, 0))
            terrain = context.active_object
            terrain.name = "Terrain"
            
            # Add subdivision and displacement for terrain variation
            subdiv_modifier = terrain.modifiers.new(name="Subdivision", type='SUBSURF')
            subdiv_modifier.levels = 3
            
            # Create terrain material
            terrain_material = bpy.data.materials.new(name="Terrain_Material")
            terrain_material.use_nodes = True
            nodes = terrain_material.node_tree.nodes
            
            # Clear default nodes and add noise texture
            nodes.clear()
            output = nodes.new(type='ShaderNodeOutputMaterial')
            principled = nodes.new(type='ShaderNodeBsdfPrincipled')
            noise = nodes.new(type='ShaderNodeTexNoise')
            color_ramp = nodes.new(type='ShaderNodeValToRGB')
            
            # Set up node connections
            terrain_material.node_tree.links.new(noise.outputs['Color'], color_ramp.inputs['Fac'])
            terrain_material.node_tree.links.new(color_ramp.outputs['Color'], principled.inputs['Base Color'])
            terrain_material.node_tree.links.new(principled.outputs['BSDF'], output.inputs['Surface'])
            
            # Configure nodes
            noise.inputs['Scale'].default_value = 5.0
            color_ramp.color_ramp.elements[0].color = (0.2, 0.5, 0.1, 1.0)  # Dark green
            color_ramp.color_ramp.elements[1].color = (0.4, 0.7, 0.2, 1.0)  # Light green
            
            terrain.data.materials.append(terrain_material)
            
            # Add sun light
            bpy.ops.object.light_add(type='SUN', location=(10, 10, 10))
            sun = context.active_object
            sun.name = "Sun"
            sun.data.energy = 5
            sun.rotation_euler = (0.3, 0.3, 0)
            
            # Add some trees (simple cylinders with spheres)
            tree_positions = [
                (5, 5, 0), (-3, 7, 0), (8, -4, 0), (-6, -2, 0)
            ]
            
            for i, pos in enumerate(tree_positions):
                # Tree trunk
                bpy.ops.mesh.primitive_cylinder_add(
                    radius=0.3, 
                    depth=4, 
                    location=(pos[0], pos[1], 2)
                )
                trunk = context.active_object
                trunk.name = f"Tree_Trunk_{i+1}"
                
                # Tree crown
                bpy.ops.mesh.primitive_uv_sphere_add(
                    radius=2,
                    location=(pos[0], pos[1], 5)
                )
                crown = context.active_object
                crown.name = f"Tree_Crown_{i+1}"
                
                # Create tree materials
                trunk_material = bpy.data.materials.new(name=f"Tree_Bark_{i+1}")
                trunk_material.use_nodes = True
                trunk_material.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.3, 0.2, 0.1, 1.0)
                trunk.data.materials.append(trunk_material)
                
                crown_material = bpy.data.materials.new(name=f"Tree_Leaves_{i+1}")
                crown_material.use_nodes = True
                crown_material.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.2, 0.6, 0.1, 1.0)
                crown.data.materials.append(crown_material)
            
            # Setup world HDRI-style lighting
            world = context.scene.world
            world.use_nodes = True
            world_nodes = world.node_tree.nodes
            world_nodes.clear()
            
            output = world_nodes.new(type='ShaderNodeOutputWorld')
            sky_texture = world_nodes.new(type='ShaderNodeTexSky')
            
            world.node_tree.links.new(sky_texture.outputs['Color'], output.inputs['Color'])
            sky_texture.sky_type = 'PREETHAM'
            sky_texture.sun_elevation = 0.5
            
            # Camera setup
            bpy.ops.object.camera_add(location=(15, -15, 8))
            camera = context.active_object
            camera.name = "Outdoor_Camera"
            camera.rotation_euler = (1.2, 0, 0.785)
            camera.data.lens = 35  # Wide angle
            context.scene.camera = camera
            
            self.logger.info("Created outdoor scene template")
            return True
            
        except Exception as e:
            self.logger.error(f"Outdoor scene creation failed: {e}")
            return False
    
    def _create_product_showcase(self, context, **kwargs) -> bool:
        """Create product showcase template"""
        try:
            # Create platform
            platform_size = kwargs.get('platform_size', 3)
            
            bpy.ops.mesh.primitive_cylinder_add(
                radius=platform_size/2,
                depth=0.2,
                location=(0, 0, 0.1)
            )
            platform = context.active_object
            platform.name = "Product_Platform"
            
            # Create platform material
            platform_material = bpy.data.materials.new(name="Platform_Material")
            platform_material.use_nodes = True
            principled = platform_material.node_tree.nodes["Principled BSDF"]
            principled.inputs[0].default_value = (0.9, 0.9, 0.9, 1.0)  # Light gray
            principled.inputs[5].default_value = 1.0  # Metallic
            principled.inputs[7].default_value = 0.1  # Roughness
            platform.data.materials.append(platform_material)
            
            # Create backdrop
            bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 4, 4))
            backdrop = context.active_object
            backdrop.name = "Product_Backdrop"
            backdrop.rotation_euler = (1.5708, 0, 0)  # 90 degrees
            
            # Backdrop material
            backdrop_material = bpy.data.materials.new(name="Backdrop_Material")
            backdrop_material.use_nodes = True
            backdrop_material.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (1, 1, 1, 1.0)
            backdrop.data.materials.append(backdrop_material)
            
            # Key light with softbox
            bpy.ops.object.light_add(type='AREA', location=(3, -2, 4))
            key_light = context.active_object
            key_light.name = "Product_Key_Light"
            key_light.data.energy = 150
            key_light.data.size = 2
            key_light.rotation_euler = (0.4, 0, 0.5)
            
            # Fill light
            bpy.ops.object.light_add(type='AREA', location=(-2, -1, 2))
            fill_light = context.active_object
            fill_light.name = "Product_Fill_Light"
            fill_light.data.energy = 50
            fill_light.data.size = 3
            fill_light.rotation_euler = (0.2, 0, -0.3)
            
            # Top light for highlights
            bpy.ops.object.light_add(type='AREA', location=(0, 0, 6))
            top_light = context.active_object
            top_light.name = "Product_Top_Light"
            top_light.data.energy = 80
            top_light.data.size = 1.5
            top_light.rotation_euler = (0, 0, 0)
            
            # Example product (cube for demonstration)
            bpy.ops.mesh.primitive_cube_add(location=(0, 0, 1))
            product = context.active_object
            product.name = "Example_Product"
            
            # Product material with some shine
            product_material = bpy.data.materials.new(name="Product_Material")
            product_material.use_nodes = True
            principled = product_material.node_tree.nodes["Principled BSDF"]
            principled.inputs[0].default_value = (0.8, 0.1, 0.1, 1.0)  # Red
            principled.inputs[7].default_value = 0.3  # Roughness
            principled.inputs[5].default_value = 0.2  # Metallic
            product.data.materials.append(product_material)
            
            # Camera with good product photography angle
            bpy.ops.object.camera_add(location=(4, -4, 3))
            camera = context.active_object
            camera.name = "Product_Camera"
            camera.rotation_euler = (1.3, 0, 0.785)
            camera.data.lens = 85  # Good for products
            context.scene.camera = camera
            
            # Set render settings for high quality
            context.scene.render.engine = 'CYCLES'
            if hasattr(context.scene, 'cycles'):
                context.scene.cycles.samples = 128
            
            self.logger.info("Created product showcase template")
            return True
            
        except Exception as e:
            self.logger.error(f"Product showcase creation failed: {e}")
            return False
    
    def _create_architectural_setup(self, context, **kwargs) -> bool:
        """Create architectural visualization setup"""
        try:
            building_width = kwargs.get('building_width', 12)
            building_length = kwargs.get('building_length', 8)
            building_height = kwargs.get('building_height', 6)
            
            # Create building base
            bpy.ops.mesh.primitive_cube_add(
                size=2,
                location=(0, 0, building_height/2)
            )
            building = context.active_object
            building.name = "Building"
            building.scale = (building_width/2, building_length/2, building_height/2)
            
            # Create building material
            building_material = bpy.data.materials.new(name="Building_Material")
            building_material.use_nodes = True
            principled = building_material.node_tree.nodes["Principled BSDF"]
            principled.inputs[0].default_value = (0.8, 0.8, 0.7, 1.0)  # Concrete color
            principled.inputs[7].default_value = 0.8  # Roughness
            building.data.materials.append(building_material)
            
            # Create ground plane
            bpy.ops.mesh.primitive_plane_add(size=building_width*3, location=(0, 0, 0))
            ground = context.active_object
            ground.name = "Ground_Plane"
            
            # Ground material
            ground_material = bpy.data.materials.new(name="Ground_Material")
            ground_material.use_nodes = True
            ground_material.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.3, 0.3, 0.3, 1.0)
            ground.data.materials.append(ground_material)
            
            # Add windows (simple for now)
            window_positions = [
                (-building_width/4, -building_length/2-0.1, building_height/3),
                (building_width/4, -building_length/2-0.1, building_height/3),
                (-building_width/4, -building_length/2-0.1, 2*building_height/3),
                (building_width/4, -building_length/2-0.1, 2*building_height/3)
            ]
            
            for i, pos in enumerate(window_positions):
                bpy.ops.mesh.primitive_cube_add(location=pos)
                window = context.active_object
                window.name = f"Window_{i+1}"
                window.scale = (1, 0.1, 0.8)
                
                # Window material (glass-like)
                window_material = bpy.data.materials.new(name=f"Window_Material_{i+1}")
                window_material.use_nodes = True
                principled = window_material.node_tree.nodes["Principled BSDF"]
                principled.inputs[0].default_value = (0.8, 0.9, 1.0, 1.0)  # Light blue
                principled.inputs[15].default_value = 1.0  # Transmission
                principled.inputs[7].default_value = 0.0  # Roughness
                window.data.materials.append(window_material)
            
            # Sun light for architectural lighting
            bpy.ops.object.light_add(type='SUN', location=(20, -10, 15))
            sun = context.active_object
            sun.name = "Architectural_Sun"
            sun.data.energy = 3
            sun.rotation_euler = (0.4, 0.2, 0)
            
            # Add some environmental elements
            # Tree
            bpy.ops.mesh.primitive_cylinder_add(
                radius=0.5,
                depth=8,
                location=(building_width, building_length, 4)
            )
            tree = context.active_object
            tree.name = "Environment_Tree"
            
            # Tree crown
            bpy.ops.mesh.primitive_uv_sphere_add(
                radius=3,
                location=(building_width, building_length, 8)
            )
            tree_crown = context.active_object
            tree_crown.name = "Tree_Crown"
            
            # Setup world with sky
            world = context.scene.world
            world.use_nodes = True
            world_nodes = world.node_tree.nodes
            world_nodes.clear()
            
            output = world_nodes.new(type='ShaderNodeOutputWorld')
            sky_texture = world_nodes.new(type='ShaderNodeTexSky')
            
            world.node_tree.links.new(sky_texture.outputs['Color'], output.inputs['Color'])
            sky_texture.sky_type = 'HOSEK_WILKIE'
            sky_texture.sun_elevation = 0.3
            sky_texture.sun_rotation = 0.2
            
            # Camera for architectural view
            bpy.ops.object.camera_add(location=(building_width*2, -building_length*2, building_height))
            camera = context.active_object
            camera.name = "Architectural_Camera"
            camera.rotation_euler = (1.2, 0, 0.785)
            camera.data.lens = 24  # Wide angle for architecture
            context.scene.camera = camera
            
            # Set render engine to Cycles for better lighting
            context.scene.render.engine = 'CYCLES'
            if hasattr(context.scene, 'cycles'):
                context.scene.cycles.samples = 256
            
            self.logger.info("Created architectural setup template")
            return True
            
        except Exception as e:
            self.logger.error(f"Architectural setup creation failed: {e}")
            return False


# Global template manager instance
template_manager = SceneTemplateManager()


def load_template(template_name: str, context, **kwargs) -> bool:
    """Load a scene template"""
    return template_manager.load_template(template_name, context, **kwargs)


def get_available_templates() -> List[Dict[str, str]]:
    """Get list of available templates"""
    return template_manager.get_available_templates()


# Module registration functions
def register():
    """Register scene templates"""
    logging.basicConfig(level=logging.INFO)

def unregister():
    """Unregister scene templates"""
    pass
