import time
import tempfile
import os
from pathlib import Path

import requests
import fal_client
import streamlit as st
from streamlit_image_comparison import image_comparison


def transform_image(image_url: str) -> str:
    handler = fal_client.submit(
        "fal-ai/flux-pro/kontext",
        arguments={
            "prompt": "Dress the person in the picture in a formal dress. Make the background a professional office setting.",
            "image_url": image_url,
        },
    )

    request_id = handler.request_id
    status = fal_client.status("fal-ai/flux-pro/kontext", request_id, with_logs=True)

    while isinstance(status, fal_client.InProgress):
        time.sleep(5)
        status = fal_client.status(
            "fal-ai/flux-pro/kontext", request_id, with_logs=True
        )

    result = fal_client.result("fal-ai/flux-pro/kontext", request_id)
    return result["images"][0]["url"]


def upload_image_to_tmp(file_bytes: bytes) -> str:
    # Save file_bytes to a temporary file and upload using fal_client.upload_file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp_file:
        tmp_file.write(file_bytes)
        tmp_file_path = tmp_file.name
    try:
        url = fal_client.upload_file(Path(tmp_file_path))
    finally:
        os.remove(tmp_file_path)
    return url



st.set_page_config(page_title="Professional Photo Maker", page_icon="🔥", layout="wide")

st.markdown(
    """
<div style='text-align: center;'>
    <h1 style='margin-bottom: 0;'>Professional Photo Maker</h1>
    <h3 style='margin-top: 0;'>Upload your photo and get a professional, business-ready portrait in seconds!</h3>
</div>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<div style='border-radius: 10px; padding: 1.2em 1.5em; margin-bottom: 1.5em;'>
<b>How does it work?</b><br>
Just upload your picture or paste an image URL. Our AI will automatically dress you in a formal outfit and place you in a professional office setting—perfect for LinkedIn, resumes, or business profiles.<br>
<ul style='margin-top: 0.5em;'>
    <li>🔗 <b>Paste an image URL</b> or <b>upload a file</b> (JPG/PNG).</li>
    <li>✨ <b>Get a professional-looking photo in one click.</b></li>
    <li>⬇️ <b>Download</b> your new business portrait or compare before/after.</li>
</ul>
</div>
""",
    unsafe_allow_html=True,
)

# --- Main UI: Two columns ---
left, right = st.columns([1, 2], gap="large", border=True)

with left:
    st.markdown("#### Input")

    image_url = st.text_input("Image URL*", "")
    uploaded_file = st.file_uploader(
        "Or upload an image file", type=["png", "jpg", "jpeg"]
    )

    valid_image_url = True
    url_checked = False
    if image_url:
        try:
            response = requests.get(image_url, timeout=3)
            valid_image_url = response.ok and response.headers.get(
                "content-type", ""
            ).startswith("image/")
            url_checked = True
        except Exception:
            valid_image_url = False
            url_checked = True

    can_run = (uploaded_file is not None) or (image_url and valid_image_url)
    run_clicked = st.button("Run", width="stretch", disabled=not can_run)

    if image_url and url_checked and not valid_image_url:
        st.error(
            "The provided URL is not a valid or accessible image. Please check the link or upload a file."
        )

    # --- Logic for input image URL ---
    input_image_url = None
    if uploaded_file is not None:
        file_bytes = uploaded_file.read()
        input_image_url = upload_image_to_tmp(file_bytes)
    elif image_url:
        input_image_url = image_url

    if can_run:
        st.image(input_image_url, use_container_width=True)


# --- Right column: Result ---
with right:
    # Use a placeholder for the status badge
    status_placeholder = st.empty()
    status_placeholder.markdown("#### Result :gray-badge[Idle]")

    # Only run transformation if Run button was clicked
    if run_clicked:
        status_placeholder.markdown("#### Result :blue-badge[In-Progress]")
        with st.spinner("Transforming image...", show_time=True, width="stretch"):
            try:
                transformed_url = transform_image(input_image_url)
            except Exception as e:
                st.error(
                    "Sorry, something went wrong while transforming your image. Please check your input and try again."
                )

        image_comparison(
            img1=input_image_url,
            img2=transformed_url,
        )
        status_placeholder.markdown("#### Result :green-badge[Completed]")
        response = requests.get(transformed_url, timeout=3)
        if response.ok:
            st.download_button(
                label="Download Transformed Image",
                data=response.content,
                file_name="transformed_image.png",
                mime="image/png",
                width="stretch",
            )
        else:
            st.error(
                "Failed to fetch the transformed image for download. Please try again."
            )

