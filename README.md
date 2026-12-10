# ROS 2 Face Detection System

## 1. Project Overview

This project implements a real-time face detection system using **ROS 2 Humble** and **OpenCV YuNet**.

The system reads frames from a video file, detects human faces, draws bounding boxes around detected faces, and publishes both the annotated images and detection coordinates through ROS 2 topics.

The project was developed and tested using Ubuntu 22.04 on WSL2.

## 2. System Architecture

The system consists of two main ROS 2 nodes and one custom interface package.

### A. Image Publisher

- Reads a video file using OpenCV.
- Publishes video frames on `/image_raw`.
- Publishes at approximately 10 FPS.
- Repeats the video when it reaches the end.

### B. Detection Node

- Subscribes to `/image_raw`.
- Uses the YuNet face detection model.
- Detects faces and draws green bounding boxes.
- Publishes annotated images on `/image_with_detection`.
- Publishes bounding-box coordinates on `/raw_detection`.

The detector uses a confidence threshold of `0.80`. An additional bounding-box filter rejects detections smaller than 8 pixels or larger than 200 pixels in width or height.

### C. Custom Interfaces

The `face_detection_interfaces` package defines two custom messages:

**BBox.msg**
```text
float64 x
float64 y
float64 w
float64 h
```

**BBoxArray.msg**
```text
BBox[] boxes
```

## 3. ROS 2 Topics

| Topic | Message Type | Description |
|---|---|---|
| `/image_raw` | `sensor_msgs/msg/Image` | Original video frames |
| `/image_with_detection` | `sensor_msgs/msg/Image` | Frames with detected faces |
| `/raw_detection` | `face_detection_interfaces/msg/BBoxArray` | Bounding-box coordinates |

## 4. Project Structure

```text
face_detection_ws/
│
├── src/
│   ├── face_detection_interfaces/
│   │   └── msg/
│   │       ├── BBox.msg
│   │       └── BBoxArray.msg
│   │
│   └── face_detection_pkg/
│       ├── face_detection_pkg/
│       │   ├── image_publisher.py
│       │   └── detection_node.py
│       ├── package.xml
│       └── setup.py
│
├── models/
│   └── face_detection_yunet_2022mar.onnx
│
└── videos/
    └── face_test_1080p.mp4
```

## 5. Requirements

- Ubuntu 22.04
- ROS 2 Humble
- Python 3
- OpenCV
- cv_bridge
- NumPy
- rqt_image_view
- YuNet ONNX model

## 6. Build the Workspace

Open a terminal and run:

```bash
source /opt/ros/humble/setup.bash

cd ~/face_detection_ws

colcon build

source ~/face_detection_ws/install/setup.bash
```

## 7. Run the Project

The system requires three terminals.

### Terminal 1 — Start the Image Publisher

```bash
source /opt/ros/humble/setup.bash
source ~/face_detection_ws/install/setup.bash

ros2 run face_detection_pkg image_publisher --ros-args -p video_source:=/home/yomna/face_detection_ws/videos/face_test_1080p.mp4
```

Replace the video path with the path to your own video file.

### Terminal 2 — Start the Detection Node

```bash
source /opt/ros/humble/setup.bash
source ~/face_detection_ws/install/setup.bash

ros2 run face_detection_pkg detection_node
```

### Terminal 3 — Visualize the Detection Results

```bash
source /opt/ros/humble/setup.bash
source ~/face_detection_ws/install/setup.bash

/opt/ros/humble/lib/rqt_image_view/rqt_image_view
```

In the image viewer, select:

```text
/image_with_detection
```

Green bounding boxes should appear around detected faces.

## 8. Monitor Detection Coordinates

To inspect the detected bounding boxes, open another terminal and run:

```bash
source /opt/ros/humble/setup.bash
source ~/face_detection_ws/install/setup.bash

ros2 topic echo /raw_detection
```

To check the published image topic:

```bash
ros2 topic hz /image_raw
```

## 9. Video Preparation

The original test video was 4K resolution (3840 × 2160) at approximately 24 FPS.

For smoother processing, it was converted to 1080p resolution at 10 FPS using FFmpeg:

```bash
ffmpeg -i face_test.mp4 -vf "scale=1920:-2,fps=10" -c:v libx264 -preset veryfast -crf 20 -an face_test_1080p.mp4
```

## 10. Face Detection Improvements

During testing, the detector initially produced false-positive detections on some background areas.

The following adjustments were made:

- YuNet was used instead of the initial Haar Cascade detector.
- The confidence threshold was increased to `0.80`.
- Very small and unusually large bounding boxes were filtered.
- A clearer video containing a small number of people was used for testing.

These changes improved the visual results on the selected test video.

## 11. Notes

- Keep the Image Publisher running while using the Detection Node.
- Start the Detection Node after the Image Publisher.
- The ONNX model must be available at the path configured in `detection_node.py`.
- The video path must match the location of the video file.
- The `build/`, `install/`, and `log/` directories are generated during the build process and should not be uploaded to GitHub.

## 12. Project Summary

This project demonstrates a ROS 2 computer vision pipeline using video streaming, face detection, custom ROS 2 messages, and image visualization.

It provides practical experience with ROS 2 publishers and subscribers, custom interfaces, OpenCV integration, ONNX-based face detection, and real-time visualization.
