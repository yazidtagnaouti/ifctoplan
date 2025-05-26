import ifcopenshell
import ifcopenshell.geom
import numpy as np
from matplotlib import pyplot as plt
from PIL import Image, ImageDraw

def get_storeys(ifc_file):
    return [storey for storey in ifc_file.by_type('IfcBuildingStorey')]


def get_storey(ifc_file, storey_name):
    """Finds an IfcBuildingStorey by name."""
    for storey in ifc_file.by_type("IfcBuildingStorey"):
        if storey.Name and storey_name.lower() in storey.Name.lower():
            return storey
    return None

def get_elements_in_storey(ifc_file, storey, type):
    """Finds all walls/slabs contained in a specific storey."""
    elements_in_storey = []
    for element in ifc_file.by_type(type):
        if type == 'IfcSlab' and hasattr(element, 'PredefinedType') and element.PredefinedType != 'FLOOR':
            continue
        if element.ContainedInStructure:
            for rel in element.ContainedInStructure:
                if rel.RelatingStructure == storey:
                    elements_in_storey.append(element)
    return elements_in_storey


def get_spaces_storey(ifc_file, storey_name):
    storey_spaces = []

    # Iterate over all spaces in the IFC file
    for space in ifc_file.by_type("IfcSpace"):
        # Check if the space is aggregated by a building storey
        for rel in space.Decomposes:
            if rel.is_a("IfcRelAggregates"):
                container = rel.RelatingObject
                # If the container is an IfcBuildingStorey and its name matches storey_name
                if container.is_a("IfcBuildingStorey") and container.Name == storey_name:
                    storey_spaces.append(space)
                    break  # No need to continue checking other relationships for this space
    settings = ifcopenshell.geom.settings()
    settings.set(settings.USE_WORLD_COORDS, True)

    spaces_profiles= {}

    for space in storey_spaces:
        try:
            shape = ifcopenshell.geom.create_shape(settings, space)
        except:
            print(f"Couldn't create shape for space {space}")

        verts = np.array(shape.geometry.verts).reshape(-1, 3)
        ios_edges = shape.geometry.edges
        edges = [ios_edges[i:i+2] for i in range(0, len(ios_edges), 2)]
        verts_2d = verts[:, :2]
        # placement_matrix = get_local_placement_matrix(space.ObjectPlacement)

        # # Apply transformation
        # verts_2d_transformed = apply_2d_transform(verts_2d, placement_matrix)
        
        profile = {'verts': verts_2d, 'edges': edges}

        spaces_profiles[space.GlobalId] = {
            "Name": space.Name,
            "Points2D": profile
        }

    return spaces_profiles


def get_stairs_storey(ifc_file, storey_name):
    storey_stairs = []

    for stair in ifc_file.by_type("IfcStair"):
        # Try finding the storey via ContainedInStructure
        for rel in stair.ContainedInStructure:
            if rel.is_a("IfcRelContainedInSpatialStructure"):
                storey = rel.RelatingStructure
                if storey.is_a("IfcBuildingStorey") and storey.Name==storey_name:
                    storey_stairs.append(stair)
    
    settings = ifcopenshell.geom.settings()
    settings.set(settings.USE_WORLD_COORDS, True)

    stairs_profiles = {}

    for stair in storey_stairs:
        components = []

        for rel in stair.IsDecomposedBy:
            for obj in rel.RelatedObjects:
                components.append(obj)

        for component in components:
            try:
                shape = ifcopenshell.geom.create_shape(settings, component)
                geometry = shape.geometry

                verts = np.array(geometry.verts).reshape(-1, 3)
                edges = np.array(geometry.edges).reshape(-1, 2)

                stairs_profiles[component.GlobalId] = {
                    "Points2D": {
                        "verts": verts[:, :2].tolist(),
                        "edges": edges.tolist()
                    },
                    "Object": component
                }

            except Exception as e:
                print(f"Could not process {component.GlobalId} ({component.is_a()}): {e}")

    return stairs_profiles


def get_elements_profiles_in_storey(ifc_file, storey_name, element_type):
    """
    General function to extract 2D profiles of elements (walls, doors, slabs, etc.)
    in a given storey.
    """
    storey = get_storey(ifc_file, storey_name)
    elements = get_elements_in_storey(ifc_file, storey, element_type)

    settings = ifcopenshell.geom.settings()
    settings.set(settings.USE_WORLD_COORDS, True)

    profiles = {}

    for element in elements:
        try:
            shape = ifcopenshell.geom.create_shape(settings, element)
            geometry = shape.geometry

            verts = np.array(geometry.verts).reshape(-1, 3)
            edges = np.array(geometry.edges).reshape(-1, 2)

            profiles[element.GlobalId] = {
                "Points2D": {
                    "verts": verts[:, :2].tolist(),
                    "edges": edges.tolist()
                },
                "Object": element
            }

        except Exception as e:
            print(f"Could not process {element.GlobalId} ({element.is_a()}): {e}")

    return profiles


def generate_plan_image(profiles, width=800, height=600, dpi=300, output_path='lines.png', line_color=(0, 0, 0), line_width=1):
    """
    Draws lines from profiles on a blank image of specified size.

    Args:
        profiles (dict): Dictionary containing vertices and edges.
        width (int): Image width in pixels.
        height (int): Image height in pixels.
        output_path (str): Path to save the image.
        line_color (tuple): RGB color for the lines.
        line_width (int): Thickness of the lines.
    """
    # Create a white background image
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)

    # First, compute the global bounding box of all points to normalize coordinates
    all_x = []
    all_y = []
    for wall_data in profiles.values():
        verts = wall_data['Points2D']['verts']
        all_x.extend([v[0] for v in verts])
        all_y.extend([v[1] for v in verts])
    
    min_x, max_x = min(all_x), max(all_x)
    min_y, max_y = min(all_y), max(all_y)

    # Expand a bit to avoid cropping
    padding = 10
    scale_x = (width - 2 * padding) / (max_x - min_x) if max_x != min_x else 1
    scale_y = (height - 2 * padding) / (max_y - min_y) if max_y != min_y else 1
    scale = min(scale_x, scale_y)

    # Draw edges scaled and translated to image coordinates
    for wall_data in profiles.values():
        verts = wall_data['Points2D']['verts']
        edges = wall_data['Points2D']['edges']

        for start_idx, end_idx in edges:
            x0, y0 = verts[start_idx]
            x1, y1 = verts[end_idx]

            # Normalize and invert Y-axis for image coordinates
            ix0 = int((x0 - min_x) * scale + padding)
            iy0 = int(height - ((y0 - min_y) * scale + padding))
            ix1 = int((x1 - min_x) * scale + padding)
            iy1 = int(height - ((y1 - min_y) * scale + padding))

            draw.line((ix0, iy0, ix1, iy1), fill=line_color, width=line_width)

    return img
