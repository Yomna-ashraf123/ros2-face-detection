from pathlib import Path

import cv2
from cv_bridge import CvBridge
from face_detection_interfaces.msg import BBox, BBoxArray
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image


class DetectionNode(Node):

    def __init__(self):
        super().__init__('detection_node')

        self.bridge = CvBridge()

        workspace_model = Path(
            '/home/nayera/mechatronics_ws/src/ros2-face-detection/models/'
            'face_detection_yunet_2023mar.onnx'
        )
        fallback_model = Path(__file__).resolve().parents[4] / 'models' / (
            'face_detection_yunet_2023mar.onnx'
        )
        default_model_path = str(
            workspace_model if workspace_model.exists() else fallback_model
        )

        self.declare_parameter('model_path', default_model_path)
        self.declare_parameter('score_threshold', 0.60)
        self.declare_parameter('nms_threshold', 0.30)
        self.declare_parameter('min_box_size', 8)
        self.declare_parameter('max_box_size', 0)  # 0 = no upper pixel cap

        model_path = (
            self.get_parameter('model_path')
            .get_parameter_value()
            .string_value
        )
        score_threshold = (
            self.get_parameter('score_threshold')
            .get_parameter_value()
            .double_value
        )
        nms_threshold = (
            self.get_parameter('nms_threshold')
            .get_parameter_value()
            .double_value
        )
        self.min_box_size = (
            self.get_parameter('min_box_size')
            .get_parameter_value()
            .integer_value
        )
        self.max_box_size = (
            self.get_parameter('max_box_size')
            .get_parameter_value()
            .integer_value
        )

        # Initialize YuNet face detector
        self.face_detector = cv2.FaceDetectorYN_create(
            model_path,
            '',
            (320, 320),
            score_threshold,
            nms_threshold,
            5000
        )

        self.subscription = self.create_subscription(
            Image,
            '/image_raw',
            self.image_callback,
            10
        )

        self.image_publisher = self.create_publisher(
            Image,
            '/image_with_detection',
            10
        )

        self.bbox_publisher = self.create_publisher(
            BBoxArray,
            '/raw_detection',
            10
        )

        self.get_logger().info(
            'YuNet Detection Node started successfully '
            f'(model: {model_path}, score_threshold: {score_threshold:.2f}, '
            f'min_box_size: {self.min_box_size}, max_box_size: {self.max_box_size})'
        )

    def image_callback(self, msg):
        try:
            # Convert ROS image to OpenCV format
            frame = self.bridge.imgmsg_to_cv2(
                msg,
                desired_encoding='bgr8'
            )

            height, width = frame.shape[:2]
            max_allowed = (
                max(width, height)
                if self.max_box_size <= 0
                else self.max_box_size
            )

            # Match detector input size to current frame resolution
            self.face_detector.setInputSize((width, height))

            # Detect faces
            _, faces = self.face_detector.detect(frame)

            bbox_array = BBoxArray()

            if faces is not None:
                for face in faces:
                    x, y, w, h = face[:4].astype(int)
                    confidence = float(face[-1])

                    # Filter out tiny noise or boxes above the configured max size
                    if (
                        w < self.min_box_size
                        or h < self.min_box_size
                        or w > max_allowed
                        or h > max_allowed
                    ):
                        continue

                    # Clamp coordinates inside frame boundaries
                    x = max(0, min(x, width - 1))
                    y = max(0, min(y, height - 1))
                    w = min(w, width - x)
                    h = min(h, height - y)

                    if w <= 0 or h <= 0:
                        continue

                    # Draw bounding box
                    cv2.rectangle(
                        frame,
                        (x, y),
                        (x + w, y + h),
                        (0, 255, 0),
                        2
                    )

                    # Display confidence score
                    cv2.putText(
                        frame,
                        f'{confidence:.2f}',
                        (x, max(y - 10, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (0, 255, 0),
                        2
                    )

                    # Populate bounding box message
                    bbox = BBox()
                    bbox.x = float(x)
                    bbox.y = float(y)
                    bbox.w = float(w)
                    bbox.h = float(h)

                    bbox_array.boxes.append(bbox)

            # Publish bounding boxes
            self.bbox_publisher.publish(bbox_array)

            # Publish annotated frame with matching header
            output_msg = self.bridge.cv2_to_imgmsg(
                frame,
                encoding='bgr8'
            )
            output_msg.header = msg.header

            self.image_publisher.publish(output_msg)

        except Exception as error:
            self.get_logger().error(
                f'Image processing error: {error}'
            )


def main(args=None):
    rclpy.init(args=args)
    node = None

    try:
        node = DetectionNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()