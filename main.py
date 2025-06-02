import streamlit as st
import tempfile
import ifcopenshell
from utils import get_storeys, get_elements_profiles_in_storey, generate_plan_image, get_stairs_storey
from PIL import Image
import cv2
import numpy as np

st.title("IFC Viewer for Storey Plans")

# --- Session State Setup ---
if "ifc_uploaded" not in st.session_state:
    st.session_state.ifc_uploaded = False
if "ifc_content" not in st.session_state:
    st.session_state.ifc_content = None
if "selected_storey" not in st.session_state:
    st.session_state.selected_storey = None
if "storey_confirmed" not in st.session_state:
    st.session_state.storey_confirmed = False
if "dwg_uploaded" not in st.session_state:
    st.session_state.dwg_uploaded = False
if "dwg_content" not in st.session_state:
    st.session_state.dwg_content = None

# --- IFC Upload ---
if not st.session_state.ifc_uploaded:
    uploaded_file = st.file_uploader("Upload an IFC file", type=["ifc"])
    if uploaded_file:
        st.session_state.ifc_content = uploaded_file.read()
        st.session_state.ifc_uploaded = True

if st.session_state.ifc_uploaded:
    with tempfile.NamedTemporaryFile(delete=False, suffix='.ifc') as tmp:
        tmp.write(st.session_state.ifc_content)
        tmp_path = tmp.name

    st.session_state.ifc_file = ifcopenshell.open(tmp_path)

    # --- Storey selection ---
    if not st.session_state.storey_confirmed:
        
        storeys = get_storeys(st.session_state.ifc_file)
        storey_names = [storey.Name for storey in storeys]

        selected_storey_name = st.selectbox("Select a storey", storey_names)
        if st.button("Confirm Storey"):
            st.session_state.selected_storey = next(
                storey for storey in storeys if storey.Name == selected_storey_name
            )
            st.session_state.storey_confirmed = True
            # Save storey name to session for later
            st.session_state.storey_name = selected_storey_name

    # --- Generate image & DWG upload ---
    if st.session_state.storey_confirmed and not st.session_state.dwg_uploaded:
        st.write(f"Selected Storey: {st.session_state.storey_name}")

        # Reopen IFC file in each rerun
        # with tempfile.NamedTemporaryFile(delete=False, suffix='.ifc') as tmp:
        #     tmp.write(st.session_state.ifc_content)
        #     tmp_path = tmp.name
        # ifc_file = ifcopenshell.open(tmp_path)

        # Extract geometry
        elements_types = ['IfcWall', 'IfcSlab', 'IfcDoor', 'IfcWindow']
        elements_profiles = {}
        for element_type in elements_types:
            elements_profiles.update(
                get_elements_profiles_in_storey(st.session_state.ifc_file, st.session_state.storey_name, element_type)
            )
        stairs = get_stairs_storey(st.session_state.ifc_file, st.session_state.storey_name)
        # Generate and display plan image
        plan_image = generate_plan_image(profiles=elements_profiles|stairs, width=1200, height=900, dpi=300)
        st.session_state.plan_image = plan_image  # Save for later
        st.image(plan_image, caption="Generated Plan Image", use_container_width=True)

        # Ask for DWG image
        dwg_file = st.file_uploader("Upload the corresponding DWG image", type=["png", "jpg", "jpeg"])
        if dwg_file:
            st.session_state.dwg_content = dwg_file.read()
            st.session_state.dwg_uploaded = True

    # --- Show both images side by side + Start comparison ---
    if st.session_state.dwg_uploaded:
        col1, col2 = st.columns(2)
        with col1:
            st.image(st.session_state.plan_image, caption="IFC Plan Image", use_container_width=True)
        with col2:
            st.image(st.session_state.dwg_content, caption="DWG Image", use_container_width=True)

        if st.button("Start Comparison"):
            st.write("Comparison logic goes here!")
