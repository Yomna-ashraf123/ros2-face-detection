
import cv2

import rclpy
from rclpy.node import Node

from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class ImagePublisher(Node):

    def __init__(self):
        super().__init__('image_publisher')

        # Video source: webcam (0) or video file path
        self.declare_parameter('video_source', '0')
        source = self.get_parameter('video_source').value

        if str(source).isdigit():
            source = int(source)

        # Open the video source
        self.cap = cv2.VideoCapture(source)

        if not self.cap.isOpened():
            raise RuntimeError(
                f'Cannot open video source: {source}'
            )

        # Get the original video frame rate
        fps = self.cap.get(cv2.CAP_PROP_FPS)

        if fps <= 0 or fps > 120:
            fps = 10.0

        self.get_logger().info(
            f'Video source opened successfully. FPS: {fps}'
        )

        # Initialize CvBridge
        self.bridge = CvBridge()

        # Create publisher
        self.publisher = self.create_publisher(
            Image,
            '/image_raw',
            10
        )

        # Publish frames according to the video FPS
        self.timer = self.create_timer(
            1.0 / fps,
            self.publish_frame
        )

        self.get_logger().info(
            'Image Publisher started successfully!'
        )

    def publish_frame(self):

        # Read the next frame
        ret, frame = self.cap.read()

        # Restart the video if it reaches the end
        if not ret:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.cap.read()

        if not ret:
            self.get_logger().warning(
                'Could not read a frame from the video source.'
            )
            return

        # Convert OpenCV image to ROS Image message
        image_message = self.bridge.cv2_to_imgmsg(
            frame,
            encoding='bgr8'
        )

        # Add timestamp and frame information
        image_message.header.stamp = (
            self.get_clock().now().to_msg()
        )

        image_message.header.frame_id = 'camera_frame'

        # Publish the image
        self.publisher.publish(image_message)


def main(args=None):

    rclpy.init(args=args)

    node = None

    try:
        node = ImagePublisher()
        rclpy.spin(node)

    except RuntimeError as error:
        print(error)

    except KeyboardInterrupt:
        pass

    finally:
        if node is not None:
            node.cap.release()
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
