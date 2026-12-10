
from setuptools import find_packages, setup

package_name = 'face_detection_pkg'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='yomna',
    maintainer_email='yomnaa501@gmail.com',
    description='ROS 2 Face Detection using OpenCV',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'image_publisher = face_detection_pkg.image_publisher:main',
            'detection_node = face_detection_pkg.detection_node:main',
        ],
    },
)

