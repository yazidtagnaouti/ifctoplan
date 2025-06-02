import streamlit as st
import tempfile
import ifcopenshell
from utils import get_elements_profiles_in_storey, generate_plan_image, generate_difference_heatmap, register, get_storeys
from PIL import Image
import io
import cv2
import numpy as np

st.set_page_config(page_title="IFC-DWG Comparison", layout="wide")
st.title("Interactive IFC-DWG Comparison Tool")

# --- Initialize Session State ---
for key in ["ifc_uploaded", "ifc_content", "storeys", "storey_name", "plan_image",
            "dwg_uploaded", "dwg_content", "heatmap_image", "ifc_loaded"]:
    if key not in st.session_state:
        st.session_state[key] = None if key in ["ifc_content", "storeys", "storey_name",
                                                 "plan_image", "dwg_content", "heatmap_image"] else False

# --- Layout Columns ---
left_col, right_col = st.columns([1, 2])

# --- LEFT COLUMN: Uploads & Controls ---
with left_col:
    st.header("Upload IFC File")
    if not st.session_state["ifc_uploaded"]:
        uploaded_ifc = st.file_uploader("Upload an IFC file", type=["ifc"])
        if uploaded_ifc:
            st.session_state["ifc_content"] = uploaded_ifc.read()
            st.session_state["ifc_uploaded"] = True
            st.success("IFC file uploaded successfully!")

            # Open IFC file ONCE to extract storeys
            with tempfile.NamedTemporaryFile(delete=False, suffix=".ifc") as tmp:
                tmp.write(st.session_state["ifc_content"])
                tmp_path = tmp.name
            ifc_file = ifcopenshell.open(tmp_path)
            st.session_state["storeys"] = get_storeys(ifc_file)

    if st.session_state["ifc_uploaded"] and st.session_state["storeys"]:
        st.header("Select Storey and Upload DWG")

        selected_storey = st.selectbox("Available storeys:", st.session_state["storeys"])

        # Upload DWG image
        dwg_file = st.file_uploader("Upload the DWG image (png/jpg)", type=["png", "jpg", "jpeg"])
        if dwg_file:
            pilimage = Image.open(dwg_file).convert("RGB")
            data = np.asarray(pilimage)
            st.session_state["dwg_content"] = data
            st.session_state["dwg_uploaded"] = True

        if st.button("Generate Plan Image & Visualize Both"):
            if not st.session_state["dwg_uploaded"]:
                st.warning("Please upload the DWG image before proceeding.")
            else:
                # --- Process everything in one step ---
                with tempfile.NamedTemporaryFile(delete=False, suffix=".ifc") as tmp:
                    tmp.write(st.session_state["ifc_content"])
                    tmp_path = tmp.name
                ifc_file = ifcopenshell.open(tmp_path)

                st.session_state["storey_name"] = selected_storey
                elements_types = ["IfcWall", "IfcSlab", "IfcDoor", "IfcWindow", "IfcStair", "IfcSpace"]
                elements_profiles = {}
                for element_type in elements_types:
                    elements_profiles.update(
                        get_elements_profiles_in_storey(ifc_file, selected_storey, element_type)
                    )
                

                # Generate IFC plan image
                plan_image = generate_plan_image(profiles=elements_profiles, width=1200, height=900)
                st.session_state["ifc_loaded"] = True
                st.session_state["plan_image"] = plan_image
                print(type(st.session_state["dwg_content"]))
                print(type(st.session_state["plan_image"]))
                st.success("Plan image generated and both images ready for visualization!")

# --- RIGHT COLUMN: Visualization ---
with right_col:
    st.header("Visualization")

    if st.session_state["ifc_loaded"] and st.session_state["dwg_uploaded"]:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("IFC Plan Image")
            st.image(st.session_state["plan_image"], use_container_width=True)
        with col2:
            st.subheader("DWG Image")
            st.image(st.session_state["dwg_content"], use_container_width=True)

        # --- Comparison ---
        if st.button("Start Comparison"):
            st.subheader("Comparison Heatmap")
            plan_img_np = st.session_state["plan_image"]
            dwg_img_np = st.session_state["dwg_content"]
            
            
            plan_img_np = cv2.threshold(cv2.cvtColor(plan_img_np,cv2.COLOR_BGR2GRAY), 240, 255, cv2.THRESH_BINARY)[1]
            dwg_img_np = cv2.threshold(cv2.cvtColor(dwg_img_np,cv2.COLOR_BGR2GRAY), 240, 255, cv2.THRESH_BINARY)[1]

            print(plan_img_np.shape, dwg_img_np.shape)


            aligned_plan_img_np = register(plan_img_np, dwg_img_np)
            
             # Resize to the same size
            dwg_img_np = cv2.resize(dwg_img_np, (plan_img_np.shape[1], plan_img_np.shape[0]))
            print(aligned_plan_img_np.shape, dwg_img_np.shape)

            hm, c = generate_difference_heatmap(dwg_img_np, aligned_plan_img_np)
           

            # diff = cv2.absdiff(plan_img_np, dwg_img_np)
            # heatmap = cv2.applyColorMap(cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY), cv2.COLORMAP_JET)

            _, heatmap_bytes = cv2.imencode(".png", hm)
            st.session_state["heatmap_image"] = heatmap_bytes.tobytes()

            st.image(st.session_state["heatmap_image"], caption="Heatmap of Differences", use_container_width=True)
            st.write(f"Coherence: {c:.2f}%")
            st.success("Comparison complete!")

