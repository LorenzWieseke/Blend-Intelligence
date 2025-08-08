"""
AI Operators - Core AI Command Execution
========================================

Main operators for executing AI-generated commands in Blender.
Handles command validation, execution, and undo integration.
"""

import bpy
from bpy.types import Operator
from bpy.props import StringProperty, BoolProperty, EnumProperty
import json
import traceback

from ..ai.commands import CommandProcessor
from ..ai.context import SceneContext
from ..utils.validation import validate_command
from ..utils.scene_utils import backup_scene_state


class AICONDUCTOR_OT_execute_command(Operator):
    """Execute an AI-generated command in Blender"""
    bl_idname = "aiconductor.execute_command"
    bl_label = "Execute AI Command"
    bl_description = "Execute an AI-generated command"
    bl_options = {'REGISTER', 'UNDO'}

    command_data: StringProperty(
        name="Command Data",
        description="JSON string containing command data",
        default="",
    )
    
    preview_mode: BoolProperty(
        name="Preview Mode",
        description="Show preview without executing",
        default=True,
    )
    
    force_execute: BoolProperty(
        name="Force Execute", 
        description="Force execution even if validation fails",
        default=False,
    )

    @classmethod
    def poll(cls, context):
        return context.mode in {'OBJECT', 'EDIT_MESH', 'SCULPT_GPENCIL'}

    def execute(self, context):
        try:
            # Parse command data
            if not self.command_data:
                self.report({'ERROR'}, "No command data provided")
                return {'CANCELLED'}
            
            command = json.loads(self.command_data)
            
            # Validate command
            if not self.force_execute:
                validation_result = validate_command(command)
                if not validation_result.is_valid:
                    self.report({'ERROR'}, f"Command validation failed: {validation_result.error}")
                    return {'CANCELLED'}
            
            # Get scene context
            scene_context = SceneContext(context)
            
            # Backup scene state for undo
            backup_scene_state(context)
            
            # Execute command
            processor = CommandProcessor(context, scene_context)
            result = processor.execute_command(command)
            
            if result.success:
                self.report({'INFO'}, result.message or "Command executed successfully")
                return {'FINISHED'}
            else:
                self.report({'ERROR'}, result.error or "Command execution failed")
                return {'CANCELLED'}
                
        except json.JSONDecodeError as e:
            self.report({'ERROR'}, f"Invalid command data: {e}")
            return {'CANCELLED'}
        except Exception as e:
            self.report({'ERROR'}, f"Execution error: {e}")
            if bpy.context.preferences.addons[__package__.split('.')[0]].preferences.debug_mode:
                print(f"AI Conductor Debug: {traceback.format_exc()}")
            return {'CANCELLED'}

    def invoke(self, context, event):
        if self.preview_mode and not bpy.context.preferences.addons[__package__.split('.')[0]].preferences.auto_execute_commands:
            return context.window_manager.invoke_props_dialog(self)
        else:
            return self.execute(context)

    def draw(self, context):
        layout = self.layout
        
        try:
            command = json.loads(self.command_data)
            
            layout.label(text="Command Preview", icon='INFO')
            
            box = layout.box()
            box.label(text=f"Action: {command.get('action', 'Unknown')}")
            box.label(text=f"Description: {command.get('description', 'No description')}")
            
            if 'parameters' in command:
                box.label(text="Parameters:")
                for key, value in command['parameters'].items():
                    box.label(text=f"  {key}: {value}")
            
            layout.separator()
            layout.prop(self, "force_execute")
            
        except:
            layout.label(text="Invalid command data", icon='ERROR')


class AICONDUCTOR_OT_batch_execute(Operator):
    """Execute multiple AI commands in batch"""
    bl_idname = "aiconductor.batch_execute"
    bl_label = "Execute Batch Commands"
    bl_description = "Execute multiple AI commands in sequence"
    bl_options = {'REGISTER', 'UNDO'}

    commands_data: StringProperty(
        name="Commands Data",
        description="JSON array of commands",
        default="",
    )
    
    stop_on_error: BoolProperty(
        name="Stop on Error",
        description="Stop batch execution if any command fails",
        default=True,
    )

    def execute(self, context):
        try:
            commands = json.loads(self.commands_data)
            if not isinstance(commands, list):
                self.report({'ERROR'}, "Commands data must be an array")
                return {'CANCELLED'}
            
            scene_context = SceneContext(context)
            processor = CommandProcessor(context, scene_context)
            
            executed = 0
            failed = 0
            
            for i, command in enumerate(commands):
                try:
                    # Validate each command
                    validation_result = validate_command(command)
                    if not validation_result.is_valid:
                        self.report({'WARNING'}, f"Command {i+1} validation failed: {validation_result.error}")
                        if self.stop_on_error:
                            break
                        failed += 1
                        continue
                    
                    # Execute command
                    result = processor.execute_command(command)
                    if result.success:
                        executed += 1
                    else:
                        failed += 1
                        self.report({'WARNING'}, f"Command {i+1} failed: {result.error}")
                        if self.stop_on_error:
                            break
                            
                except Exception as e:
                    failed += 1
                    self.report({'WARNING'}, f"Command {i+1} error: {e}")
                    if self.stop_on_error:
                        break
            
            self.report({'INFO'}, f"Batch execution complete: {executed} succeeded, {failed} failed")
            return {'FINISHED'}
            
        except json.JSONDecodeError as e:
            self.report({'ERROR'}, f"Invalid commands data: {e}")
            return {'CANCELLED'}
        except Exception as e:
            self.report({'ERROR'}, f"Batch execution error: {e}")
            return {'CANCELLED'}


class AICONDUCTOR_OT_emergency_stop(Operator):
    """Emergency stop for AI operations"""
    bl_idname = "aiconductor.emergency_stop"
    bl_label = "Emergency Stop"
    bl_description = "Stop all AI operations immediately"
    bl_options = {'REGISTER'}

    def execute(self, context):
        # Signal all AI operations to stop
        scene_context = SceneContext(context)
        scene_context.emergency_stop = True
        
        self.report({'INFO'}, "Emergency stop activated")
        return {'FINISHED'}


class AICONDUCTOR_OT_undo_ai_command(Operator):
    """Undo the last AI command"""
    bl_idname = "aiconductor.undo_ai_command" 
    bl_label = "Undo AI Command"
    bl_description = "Undo the last AI-executed command"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Use Blender's built-in undo for now
        bpy.ops.ed.undo()
        self.report({'INFO'}, "Undid last AI command")
        return {'FINISHED'}


# Register classes
classes = [
    AICONDUCTOR_OT_execute_command,
    AICONDUCTOR_OT_batch_execute,
    AICONDUCTOR_OT_emergency_stop,
    AICONDUCTOR_OT_undo_ai_command,
]

def register():
    for cls in classes:
        bpy.utils.register_class(cls)

def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
