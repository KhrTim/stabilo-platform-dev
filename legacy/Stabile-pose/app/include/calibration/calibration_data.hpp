#pragma once

#include <map>
#include <opencv2/core.hpp>
#include <string>
#include <vector>

namespace pose3d {

struct CameraIntrinsic {
    int id;
    cv::Mat camera_matrix;
    cv::Mat dist_coeffs;
    cv::Size image_size;
};

struct CameraExtrinsic {
    int camera1_id;
    int camera2_id;
    cv::Mat rotation_matrix;
    cv::Mat translation;
};

class CalibrationData {
public:
    bool loadFromJson(const std::string& path);

    const CameraIntrinsic& getIntrinsic(int camera_id) const;
    const CameraExtrinsic& getExtrinsic(int cam1_id, int cam2_id) const;

    std::pair<cv::Mat, cv::Mat> getCameraPose(int camera_id) const;

    const std::vector<int>& getCameraIds() const { return camera_ids_; }

private:
    std::vector<int> camera_ids_;
    std::map<int, CameraIntrinsic> intrinsics_;
    std::map<std::string, CameraExtrinsic> extrinsics_;

    static std::string makeExtrinsicKey(int cam1, int cam2);
};

}  // namespace pose3d
