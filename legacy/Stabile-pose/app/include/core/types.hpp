#pragma once

#include <array>
#include <opencv2/core.hpp>
#include <string>
#include <vector>

namespace pose3d {

constexpr int NUM_KEYPOINTS = 17;
constexpr int NUM_CONNECTIONS = 19;

struct Keypoint {
    float x = 0.0f;
    float y = 0.0f;
    float confidence = 0.0f;

    bool valid() const { return confidence > 0.0f; }
};

struct Skeleton2D {
    std::array<Keypoint, NUM_KEYPOINTS> keypoints;
    cv::Rect bbox;
    float confidence = 0.0f;
};

struct Skeleton3D {
    std::array<cv::Point3f, NUM_KEYPOINTS> keypoints_3d;
    std::array<float, NUM_KEYPOINTS> keypoints_conf;
    cv::Rect original_bbox;
    int id = -1;
};

struct Frame {
    cv::Mat image;
    int camera_id = -1;
    int64_t timestamp_ms = 0;
};

constexpr std::array<const char*, NUM_KEYPOINTS> COCO_KEYPOINT_NAMES = {
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle"
};

constexpr std::array<std::pair<int, int>, NUM_CONNECTIONS> SKELETON_CONNECTIONS = {{
    {0, 1}, {0, 2}, {1, 3}, {2, 4},
    {5, 6}, {5, 7}, {7, 9}, {6, 8}, {8, 10},
    {5, 11}, {6, 12}, {11, 12},
    {11, 13}, {13, 15}, {12, 14}, {14, 16},
    {0, 5}, {0, 6}, {3, 5}
}};

}  // namespace pose3d
