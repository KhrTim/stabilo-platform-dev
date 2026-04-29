#pragma once

#include "calibration/calibration_data.hpp"
#include "core/types.hpp"
#include <utility>
#include <vector>

namespace pose3d {

class Reconstruction {
public:
    explicit Reconstruction(const CalibrationData& calibration);

    std::vector<std::pair<int, int>> matchPoses(
        const std::vector<Skeleton2D>& poses1,
        const std::vector<Skeleton2D>& poses2,
        int cam1_id, int cam2_id);

    Skeleton3D triangulate(
        const Skeleton2D& pose1,
        const Skeleton2D& pose2,
        int cam1_id, int cam2_id);

    cv::Point3f triangulatePoint(
        const cv::Point2f& pt1, const cv::Point2f& pt2,
        int cam1_id, int cam2_id);

private:
    const CalibrationData& calibration_;
};

}  // namespace pose3d
