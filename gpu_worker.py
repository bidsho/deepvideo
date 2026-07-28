import cv2
import numpy as np
import insightface
from insightface.app import FaceAnalysis
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import urllib.request
import json
import os

app = FastAPI()

# 1. Enable CORS for cross-origin requests via RunPod proxy
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Global CUDA Model Initialization
print("[GPU Microservice] Loading InsightFace modules with CUDA Execution Provider...")
face_analyzer = FaceAnalysis(name='buffalo_l', providers=['CUDAExecutionProvider', 'CPUExecutionProvider'])
face_analyzer.prepare(ctx_id=0, det_size=(640, 640))

# Ensure inswapper model weights exist locally or fetch automatically from working HuggingFace mirror
MODEL_PATH = "inswapper_128.onnx"
if not os.path.exists(MODEL_PATH):
    print("[GPU Microservice] Downloading inswapper_128.onnx model...")
    url = "https://huggingface.co/ezioruan/inswapper_128.onnx/resolve/main/inswapper_128.onnx"
    urllib.request.urlretrieve(url, MODEL_PATH)

swapper = insightface.model_zoo.get_model(MODEL_PATH, providers=['CUDAExecutionProvider', 'CPUExecutionProvider'])

@app.get("/health")
async def health_check():
    return {"status": "ok", "gpu_active": True}

# 3. Route configured for both root websocket path (/ws) and endpoint route (/ws/swap)
@app.websocket("/ws")
@app.websocket("/ws/swap")
async def websocket_face_swap(websocket: WebSocket):
    await websocket.accept()
    client_id = id(websocket)
    print(f"[GPU Microservice] Client {client_id} connected.")
    
    target_face = None

    try:
        while True:
            # Receive either text (JSON initialization) or binary (JPEG webcam frame)
            message = await websocket.receive()

            # Handle Text JSON (Target Avatar Image Initialization)
            if "text" in message:
                try:
                    data = json.loads(message["text"])
                    if data.get("type") == "init" and "target_image_url" in data:
                        target_url = data["target_image_url"]
                        req = urllib.request.urlopen(target_url)
                        arr = np.asarray(bytearray(req.read()), dtype=np.uint8)
                        ref_img = cv2.imdecode(arr, cv2.IMREAD_COLOR)

                        if ref_img is not None:
                            detected_faces = face_analyzer.get(ref_img)
                            if detected_faces:
                                target_face = detected_faces[0]
                                print(f"[GPU Microservice] Target face successfully set for Client {client_id}.")
                                await websocket.send_json({"status": "ready"})
                            else:
                                await websocket.send_json({"status": "error", "message": "No face detected in target avatar."})
                except Exception as e:
                    print(f"[GPU Microservice] Target initialization error: {e}")

            # Handle Binary Data (Live Streaming Webcam Frames)
            elif "bytes" in message:
                if target_face is None:
                    continue

                bytes_data = message["bytes"]
                nparr = np.frombuffer(bytes_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                if frame is None:
                    continue

                # Detect face in incoming webcam stream
                faces = face_analyzer.get(frame)

                # Apply GPU face swap on detected face
                if faces:
                    frame = swapper.get(frame, faces[0], target_face, paste_back=True)

                # Encode frame back to JPEG and send back to frontend
                _, encoded_img = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
                await websocket.send_bytes(encoded_img.tobytes())

    except WebSocketDisconnect:
        print(f"[GPU Microservice] Client {client_id} disconnected.")
    except Exception as e:
        print(f"[GPU Microservice] Exception error: {e}")
        try:
            await websocket.close()
        except:
            pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)