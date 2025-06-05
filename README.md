# IFC to Plan

IFC to Plan is a tool designed to convert IFC (Industry Foundation Classes) files into an image of a floor plan suitable for architectural and engineering workflows. It streamlines the process of extracting, visualizing and comparing building data from IFC models.

## Features

- Extracts geometrical data from IFC files to generate floor plan images
- Supports common IFC schema versions
- Compares the generated plan with the original DWG plan
- Generates an image (Heatmap) that shows differences between the IFC and DWG

## Usage

1. **Clone the repository:**
    ```bash
    git clone https://github.com/yazidtagnaouti/ifctoplan
    cd ifctoplan
    ```

2. **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3. **Run the converter:**
    ```bash
    streamlit run app.py
    ```

## Screenshots

![IFC to Plan Interface](assets/interface.png)

Below an example of the resulting image of a comparison

![Differences' heatmap](assets/comparison.png)

