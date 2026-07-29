import sys
import os

# Add system Python's site-packages to path to use working TensorFlow installation
sys_python_site = r"C:\Users\soura\AppData\Local\Programs\Python\Python313\Lib\site-packages"
if sys_python_site not in sys.path:
    sys.path.insert(0, sys_python_site)

from flask import Flask, render_template, request, url_for
import numpy as np
import json
from uuid import uuid4
from PIL import Image, UnidentifiedImageError
import tensorflow as tf
from keras.preprocessing import image as keras_image
from werkzeug.utils import secure_filename
import pickle

# Monkey patch to fix Keras 3 compatibility issue with quantization_config
import keras
from keras import layers

original_dense_init = layers.Dense.__init__

def patched_dense_init(self, units, **kwargs):
    kwargs.pop('quantization_config', None)
    original_dense_init(self, units, **kwargs)

layers.Dense.__init__ = patched_dense_init

# -------------------- INIT --------------------
app = Flask(__name__)

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# -------------------- LOAD MODELS --------------------
image_model = tf.keras.models.load_model("best_skin_model.keras", compile=False)
symptom_model = pickle.load(open("symptoms_model.pkl", "rb"))

# Load classes
with open("classes.json", "r") as f:
    class_indices = json.load(f)

classes = [k for k, v in sorted(class_indices.items(), key=lambda x: x[1])]

# Symptom columns (IMPORTANT: same order as dataset)
symptom_columns = [
    "itching","redness","pain","pus","swelling",
    "dry_skin","burning","lumps","scaling","fever"
]

# -------------------- FUNCTIONS --------------------
def predict_image(img_path):
    img = keras_image.load_img(img_path, target_size=(224,224))
    img_array = keras_image.img_to_array(img) / 255.0
    img_array = np.expand_dims(img_array, axis=0)

    pred = image_model.predict(img_array)
    class_name = classes[np.argmax(pred)]
    confidence = float(np.max(pred))

    return class_name, confidence


def predict_symptoms(selected_symptoms):
    input_data = [0] * len(symptom_columns)

    for s in selected_symptoms:
        if s in symptom_columns:
            index = symptom_columns.index(s)
            input_data[index] = 1

    input_data = np.array(input_data).reshape(1, -1)
    result = symptom_model.predict(input_data)[0]

    return result


def final_prediction(img_result, sym_result):
    img_class, confidence = img_result

    if img_class == sym_result:
        return f"{img_class} (Confidence: {confidence*100:.2f}%)"
    return f"Image suggests {img_class} (Confidence: {confidence*100:.2f}%), Symptoms suggest {sym_result}."


# -------------------- ROUTES --------------------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():

    # ---- IMAGE ----
    if "image" not in request.files:
        return render_template("index.html", result="No image file part found.")

    file = request.files["image"]
    if file.filename == "":
        return render_template("index.html", result="Please select an image to upload.")

    filename = secure_filename(file.filename)
    if filename == "":
        filename = f"image_{uuid4().hex}.png"

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    try:
        with Image.open(filepath) as img:
            img.verify()
    except (UnidentifiedImageError, OSError):
        return render_template("index.html", result="Unable to load image. Please upload a valid image file.")

    try:
        img_result = predict_image(filepath)
    except Exception:
        return render_template("index.html", result="Unable to process image. Please upload a valid image file.")

    image_url = url_for("static", filename=f"uploads/{filename}")

    # ---- SYMPTOMS ----
    selected_symptoms = request.form.getlist("symptoms")
    sym_result = predict_symptoms(selected_symptoms)

    # ---- FINAL ----
    final = final_prediction(img_result, sym_result)

    return render_template("index.html", result=final, image_url=image_url)


# -------------------- RUN --------------------
if __name__ == "__main__":
    app.run(debug=True)