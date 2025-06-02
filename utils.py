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


def register(img1: np.array, img2: np.array) -> np.array:
    """Registers two images based on their features.

    Args:
        img1 (np.array): The first image to register.
        img2 (np.array): The second image to register.

    Returns:
        np.array: The aligned version of the first image.
    """

    sift = cv2.SIFT_create(nfeatures=5000, contrastThreshold=0.02, edgeThreshold=10, sigma=1.6)
    kp1, des1 = sift.detectAndCompute(img1, None)
    kp2, des2 = sift.detectAndCompute(img2, None)

    # FLANN matcher
    FLANN_INDEX_KDTREE = 1
    index_params = dict(algorithm=FLANN_INDEX_KDTREE, trees=5)
    search_params = dict(checks=50)
    flann = cv2.FlannBasedMatcher(index_params, search_params)

    matches = flann.knnMatch(des1, des2, k=2)

    # Apply Lowe's ratio test
    good_matches = []
    for m, n in matches:
        if m.distance < 0.8 * n.distance:
            good_matches.append(m)

    # Extract location of good matches
    if len(good_matches) >= 3:  # Need at least 3 for affine
        src_pts = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
        dst_pts = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)

        # Estimate affine transformation matrix
        M, inliers = cv2.estimateAffine2D(src_pts, dst_pts, ransacReprojThreshold=5.0)  # M is 2x3

        if M is not None:
            print("Affine transformation matrix:\n", M)

            # Apply affine transformation to img1 to warp it to img2's plane
            rows, cols= img2.shape
            aligned_img1 = cv2.warpAffine(img1, M, (cols, rows), borderValue=(255,255,255))

            # Show the aligned image and original side by side
            # plt.figure(figsize=(12, 6))
            # plt.subplot(131), plt.imshow(img1, cmap='gray'), plt.title('Original img1')
            # plt.subplot(132), plt.imshow(img2, cmap='gray'), plt.title('Reference img2')
            # plt.subplot(133), plt.imshow(aligned_img1, cmap='gray'), plt.title('Warped img1')
            # plt.show()

            return cv2.threshold(aligned_img1, 240, 255, cv2.THRESH_BINARY)[1]
        else:
            print("Could not estimate affine transformation.")
    else:
        print("Not enough good matches found.")
    return None

def generate_difference_heatmap(dwg_np, ifc_np, diff_threshold=240):
    # Apply erosion to both for noise reduction
    kernel = np.ones((3, 3), np.uint8)
    img1 = cv2.erode(dwg_np, kernel, iterations=1)
    img2 = cv2.erode(ifc_np, kernel, iterations=1)
    img1 = cv2.GaussianBlur(img1, (21, 21), 0)
    img2 = cv2.GaussianBlur(img2, (21, 21), 0)

    # img1 = dwg_np
    # img2= ifc_np

    # Resize if shapes differ
    if img1.shape != img2.shape:
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))


    # Convert to grayscale
    # img1_gray = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
    # img2_gray = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

    # Create mask for non-white pixels
    mask1 = img1 < 240
    mask2 = img2 < 240
    combined_mask = mask1 | mask2

    # Compute absolute difference
    diff = cv2.absdiff(img1, img2)
    # diff_gray = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)

    # Apply threshold to get incoherent pixels
    _, diff_thresh = cv2.threshold(diff, diff_threshold, 255, cv2.THRESH_BINARY)

    # Count incoherent pixels only in non-white areas
    incoherent_pixels = diff_thresh[combined_mask]
    num_incoherent = np.count_nonzero(incoherent_pixels)
    total_pixels = np.count_nonzero(combined_mask)
    
    if total_pixels > 0:
        percent_incoherent = (num_incoherent / total_pixels) * 100
    else:
        percent_incoherent = 0

    print(f"Incoherent Pixels: {num_incoherent} / {total_pixels} "
          f"({percent_incoherent:.2f}%)")

    # Normalize for heatmap
    diff_normalized = cv2.normalize(diff, None, 0, 255, cv2.NORM_MINMAX)

    # Generate heatmap
    heatmap = cv2.applyColorMap(diff_normalized, cv2.COLORMAP_JET)


    coherence = 100 - percent_incoherent

    

    return heatmap, coherence
