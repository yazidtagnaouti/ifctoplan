import ifcopenshell, cv2
import ifcopenshell.geom
import numpy as np
from PIL import Image, ImageDraw

def load_ifc(ifc_file_path: str) -> ifcopenshell.file:
    """Loads an IFC file.

    Args:
        ifc_file_path (str): The path to the IFC file.

    Returns:
        ifcopenshell.file: The loaded IFC file.
    """
    ifc_file = ifcopenshell.open(ifc_file_path)
    return ifc_file

def get_storey(ifc_file: ifcopenshell.file, storey_name: str) -> ifcopenshell.entity_instance:
    """Finds an IfcBuildingStorey by name.

    Args:
        ifc_file (ifcopenshell.file): The IFC file to search.
        storey_name (str): The name of the storey to find.

    Returns:
        ifcopenshell.entity_instance: The found storey or None if not found.
    """
    for storey in ifc_file.by_type("IfcBuildingStorey"):
        if storey.Name and storey_name.lower() in storey.Name.lower():
            return storey
    return None

def get_storeys(ifc_file: ifcopenshell.file) -> list[str]:
    """Gets all storey names from the IFC file.

    Args:
        ifc_file (ifcopenshell.file): The IFC file to search.

    Returns:
        list[str]: A list of all building storeys found.
    """
    return [storey.Name for storey in ifc_file.by_type("IfcBuildingStorey") if storey.Name]

def get_elements_in_storey(ifc_file: ifcopenshell.file, storey: ifcopenshell.entity_instance, type: str) -> list[ifcopenshell.entity_instance]:
    """Gets all elements of the given type contained in a specific building storey.

    Args:
        ifc_file (ifcopenshell.file): The IFC file to search within.
        storey (ifcopenshell.entity_instance): The storey instance to find elements in.
        type (str): The IFC type to search for (e.g. 'IfcWall', 'IfcDoor').

    Returns:
        list[ifcopenshell.entity_instance]: A list of elements of the specified type contained in the storey.
    """
    elements_in_storey = []
    for element in ifc_file.by_type(type):
        if type=="IfcSpace":
            for rel in element.Decomposes:
                if rel.is_a("IfcRelAggregates"):
                    container = rel.RelatingObject
                    # If the container is an IfcBuildingStorey and its name matches storey_name
                    if container.is_a("IfcBuildingStorey") and container.Name == storey.Name:
                        elements_in_storey.append(element)
                        break
        elif type=="IfcStair":
            for rel in element.ContainedInStructure:
                if rel.is_a("IfcRelContainedInSpatialStructure"):
                    st = rel.RelatingStructure
                    if storey.is_a("IfcBuildingStorey") and st.Name==storey.Name:
                        elements_in_storey.append(element)
        elif element.ContainedInStructure:
            for rel in element.ContainedInStructure:
                if rel.RelatingStructure == storey:
                    elements_in_storey.append(element)

    return elements_in_storey


def get_elements_profiles_in_storey(ifc_file: ifcopenshell.file, storey_name: str, element_type: str) -> dict:
    """Gets the 2D profiles (vertices and edges) of all elements of a given type in a specific building storey.

    Args:
        ifc_file (ifcopenshell.file): The IFC file to extract elements from
        storey_name (str): The name of the building storey to search in
        element_type (str): The IFC element type to extract (e.g. 'IfcWall', 'IfcSpace')

    Returns:
        dict: Dictionary containing the 2D profiles for each element, keyed by element GlobalId.
              Each profile contains 'Points2D' with vertices and edges lists, and the original 'Object'.
    """
    storey = get_storey(ifc_file, storey_name)
    elements = get_elements_in_storey(ifc_file, storey, element_type)

    settings = ifcopenshell.geom.settings()
    settings.set(settings.USE_WORLD_COORDS, True)

    profiles = {}
    if element_type=="IfcStair":
        for stair in elements:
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

                    profiles[component.GlobalId] = {
                        "Points2D": {
                            "verts": verts[:, :2].tolist(),
                            "edges": edges.tolist()
                        },
                        "Object": component
                    }

                except Exception as e:
                    print(f"Could not process {component.GlobalId} ({component.is_a()}): {e}")

    else:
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



def generate_plan_image(profiles: dict, width=1600, height=1200, line_color=(0, 0, 0), line_width=1) -> np.array:
    """Generates a 2D plan image from the given profiles.

    Args:
        profiles (dict): A dictionary containing the profiles to draw.
        width (int, optional): The width of the image. Defaults to 1600.
        height (int, optional): The height of the image. Defaults to 1200.
        line_color (tuple, optional): The color of the lines. Defaults to (0, 0, 0).
        line_width (int, optional): The width of the lines. Defaults to 1.

    Returns:
        np.array: The generated plan image.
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

    return np.array(img)

import streamlit as st

def register(img1: np.array, img2: np.array) -> np.array:
    """Registers two images based on their features

    Args:
        img1 (np.array): The first image to register.
        img2 (np.array): The second image to register.

    Returns:
        np.array: The aligned version of the first image.
    """

    kernel = np.ones((3, 3), np.uint8)
    img1_eroded = cv2.erode(img1, kernel, iterations=5)
    img2_eroded = cv2.erode(img2, kernel, iterations=5)

    sift = cv2.SIFT_create(nfeatures=2000)
    kp1, des1 = sift.detectAndCompute(img1_eroded, None)
    kp2, des2 = sift.detectAndCompute(img2_eroded, None)

    # FLANN matcher
    FLANN_INDEX_KDTREE = 1
    index_params = dict(algorithm=FLANN_INDEX_KDTREE, trees=5)
    search_params = dict(checks=500)
    flann = cv2.FlannBasedMatcher(index_params, search_params)

    matches = flann.knnMatch(des1, des2, k=2)

    # Apply Lowe's ratio test
    good_matches = []
    for m, n in matches:
        if m.distance < 0.8* n.distance:
            good_matches.append(m)

    # Extract location of good matches
    if len(good_matches) >= 3:  # Need at least 3 for affine
        src_pts = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
        dst_pts = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)

        # Estimate affine transformation matrix
        M, inliers = cv2.estimateAffine2D(src_pts, dst_pts, ransacReprojThreshold=5.0)  # M is 2x3

        if M is not None:
            # Apply affine transformation to img1 to warp it to img2's plane
            rows, cols= img2.shape
            aligned_img1 = cv2.warpAffine(img1, M, (cols, rows), borderValue=(255,255,255))
            return cv2.threshold(aligned_img1, 240, 255, cv2.THRESH_BINARY)[1]
        else:
            print("Could not estimate affine transformation.")
    else:
        print("Not enough good matches found.")

def generate_difference_heatmap(dwg_np, ifc_np, diff_threshold=70):
    # Make copies
    img1 = dwg_np.copy()
    img2 = ifc_np.copy()
    # Apply erosion to both for noise reduction
    kernel = np.ones((3, 3), np.uint8)
    img1 = cv2.erode(img1, kernel, iterations=1)
    img2 = cv2.erode(img2, kernel, iterations=1)
    img1 = cv2.GaussianBlur(img1, (25, 25), 0)
    img2 = cv2.GaussianBlur(img2, (25, 25), 0)

    # Resize if shapes differ
    if img1.shape != img2.shape:
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))

    # Compute absolute difference
    diff = cv2.absdiff(img1, img2)
   
    # Normalize for heatmap
    diff_normalized = cv2.normalize(diff, None, 0, 255, cv2.NORM_MINMAX)

    # keep only pixels > diff_threshold and make the others 0
    thresholded = diff_normalized
    thresholded = thresholded.astype(np.float32)

    thresholded[(thresholded <= diff_threshold-30) & (thresholded != 0)] *= 0.2
    thresholded[(thresholded >= diff_threshold) & (thresholded < 255)] *= 1.5
    thresholded[thresholded > 255] = 255

    thresholded = thresholded.astype(np.uint8)

    # _, thresholded = cv2.threshold(diff_normalized, diff_threshold, 255, cv2.THRESH_BINARY)

    thresholded_strict = cv2.threshold(diff_normalized, diff_threshold, 255, cv2.THRESH_BINARY)[1]

    different_pixels = np.count_nonzero(thresholded_strict)

    # merge img1 and img2
    if dwg_np.shape != ifc_np.shape:
        ifc_np = cv2.resize(ifc_np, (dwg_np.shape[1], dwg_np.shape[0]))
    merged = cv2.addWeighted(dwg_np, 0.5, ifc_np, 0.5, 0)
    drawn_pixels = np.count_nonzero(255- merged)
    print("drawn pixels:", drawn_pixels)
    print("different pixels:", different_pixels)

    coherence = 100 - ((different_pixels / drawn_pixels) * 100)
    if coherence < 0:
        coherence = 0

    # Generate heatmap
    heatmap = cv2.applyColorMap(thresholded, cv2.COLORMAP_JET)
    heatmap = cv2.GaussianBlur(heatmap, (9, 9), 0)
    
    # convert dwg_np to rgb
    ifc_np_rgb = cv2.cvtColor(ifc_np, cv2.COLOR_BGR2RGB)

    dwg_np_rgb = cv2.cvtColor(dwg_np, cv2.COLOR_BGR2RGB)

    # merge dwg_np_rgb with heatmap
    merged_ifc = cv2.addWeighted(heatmap, 1, 255-ifc_np_rgb, 0.4, 0)
    merged_dwg = cv2.addWeighted(heatmap, 1, 255-dwg_np_rgb, 0.4, 0)
    return merged_dwg, merged_ifc, coherence
