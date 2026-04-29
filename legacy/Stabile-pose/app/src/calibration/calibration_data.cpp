#include "calibration/calibration_data.hpp"
#include <fstream>
#include <nlohmann/json.hpp>
#include <stdexcept>

namespace pose3d {

using json = nlohmann::json;

std::string CalibrationData::makeExtrinsicKey(int cam1, int cam2) {
    return "cam" + std::to_string(cam1) + "_to_cam" + std::to_string(cam2);
}

bool CalibrationData::loadFromJson(const std::string& path) {
    std::ifstream file(path);
    if (!file.is_open()) {
        return false;
    }

    json j;
    file >> j;

    camera_ids_.clear();
    intrinsics_.clear();
    extrinsics_.clear();

    for (const auto& cam : j["cameras"]) {
        CameraIntrinsic intrinsic;
        intrinsic.id = cam["id"];
        camera_ids_.push_back(intrinsic.id);

        auto matrix = cam["camera_matrix"];
        intrinsic.camera_matrix = cv::Mat(3, 3, CV_64F);
        for (int i = 0; i < 3; ++i) {
            for (int k = 0; k < 3; ++k) {
                intrinsic.camera_matrix.at<double>(i, k) = matrix[i][k];
            }
        }

        auto dist = cam["dist_coeffs"];
        intrinsic.dist_coeffs = cv::Mat(1, static_cast<int>(dist.size()), CV_64F);
        for (size_t i = 0; i < dist.size(); ++i) {
            intrinsic.dist_coeffs.at<double>(0, i) = dist[i];
        }

        auto size = cam["image_size"];
        intrinsic.image_size = cv::Size(size[0], size[1]);

        intrinsics_[intrinsic.id] = intrinsic;
    }

    for (const auto& ext : j["extrinsic"]) {
        CameraExtrinsic extrinsic;
        extrinsic.camera1_id = ext["camera1_id"];
        extrinsic.camera2_id = ext["camera2_id"];

        auto rot = ext["rotation_matrix"];
        extrinsic.rotation_matrix = cv::Mat(3, 3, CV_64F);
        for (int i = 0; i < 3; ++i) {
            for (int k = 0; k < 3; ++k) {
                extrinsic.rotation_matrix.at<double>(i, k) = rot[i][k];
            }
        }

        auto trans = ext["translation"];
        extrinsic.translation = cv::Mat(3, 1, CV_64F);
        for (int i = 0; i < 3; ++i) {
            extrinsic.translation.at<double>(i, 0) = trans[i];
        }

        std::string key = ext["key"];
        extrinsics_[key] = extrinsic;
    }

    return true;
}

const CameraIntrinsic& CalibrationData::getIntrinsic(int camera_id) const {
    auto it = intrinsics_.find(camera_id);
    if (it == intrinsics_.end()) {
        throw std::runtime_error("No intrinsic for camera " + std::to_string(camera_id));
    }
    return it->second;
}

const CameraExtrinsic& CalibrationData::getExtrinsic(int cam1_id, int cam2_id) const {
    std::string key = makeExtrinsicKey(cam1_id, cam2_id);
    auto it = extrinsics_.find(key);
    if (it == extrinsics_.end()) {
        throw std::runtime_error("No extrinsic for cameras " +
            std::to_string(cam1_id) + " -> " + std::to_string(cam2_id));
    }
    return it->second;
}

std::pair<cv::Mat, cv::Mat> CalibrationData::getCameraPose(int camera_id) const {
    if (camera_ids_.empty()) {
        throw std::runtime_error("No cameras loaded - call loadFromJson() first");
    }
    if (camera_id == camera_ids_[0]) {
        return {cv::Mat::eye(3, 3, CV_64F), cv::Mat::zeros(3, 1, CV_64F)};
    }
    const auto& ext = getExtrinsic(camera_ids_[0], camera_id);
    return {ext.rotation_matrix.clone(), ext.translation.clone()};
}

}  // namespace pose3d
