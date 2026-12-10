import cv2

import rclpy
from rclpy.node import Node

from sensor_msgs.msg import Image
from cv_bridge import CvBridge

from face_detection_interfaces.msg import BBox, BBoxArray


class DetectionNode(Node):

    def __init__(self):
        super().__init__('detection_node')

        self.bridge = CvBridge()

        model_path = (
            '/home/yomna/face_detection_ws/models/'
            'face_detection_yunet_2022mar.onnx'
        )

        # Initialize YuNet face detector
        self.face_detector = cv2.FaceDetectorYN_create(
            model_path,
            '',
            (320, 320),
            0.80,   # Confidence threshold
            0.30,   # NMS threshold
            5000    # Maximum detections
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
            'YuNet Detection Node started successfully'
        )

    def image_callback(self, msg):

        try:
            # Convert ROS image to OpenCV format
            frame = self.bridge.imgmsg_to_cv2(
                msg,
                desired_encoding='bgr8'
            )

            height, width = frame.shape[:2]

            # Use the original image resolution
            self.face_detector.setInputSize((width, height))

            # Detect faces
            _, faces = self.face_detector.detect(frame)

            bbox_array = BBoxArray()

            if faces is not None:

                for face in faces:

                    x, y, w, h = face[:4].astype(int)
                    confidence = float(face[-1])

                    # Ignore invalid or extremely small detections
                    if w < 8 or h < 8 or w > 200 or h > 200 :
                        continue

                    # Keep coordinates inside the image
                    x = max(0, x)
                    y = max(0, y)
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

                    # Display confidence
                    cv2.putText(
                        frame,
                        f'{confidence:.2f}',
                        (x, max(y - 10, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (0, 255, 0),
                        2
                    )

                    # Create bounding box message
                    bbox = BBox()
                    bbox.x = float(x)
                    bbox.y = float(y)
                    bbox.w = float(w)
                    bbox.h = float(h)

                    bbox_array.boxes.append(bbox)

            # Publish bounding boxes
            self.bbox_publisher.publish(bbox_array)

            # Convert annotated frame to ROS Image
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
