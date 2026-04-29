#include "core/reconstruction.hpp"
#include <opencv2/calib3d.hpp>
#include <algorithm>
#include <limits>
#include <cmath>
#include <iostream>

namespace pose3d {

Reconstruction::Reconstruction(const CalibrationData& calibration)
    : calibration_(calibration) {}

cv::Point3f Reconstruction::triangulatePoint(
    const cv::Point2f& pt1, const cv::Point2f& pt2,
    int cam1_id, int cam2_id) {

    static int debug_count = 0;
    bool debug = (++debug_count % 500 == 1);  // Debug first call and every 500th

    const auto& intr1 = calibration_.getIntrinsic(cam1_id);
    const auto& intr2 = calibration_.getIntrinsic(cam2_id);
    auto [R1, T1] = calibration_.getCameraPose(cam1_id);
    auto [R2, T2] = calibration_.getCameraPose(cam2_id);

    if (debug) {
        std::cout << "\n=== Triangulation Debug ===" << std::endl;
        std::cout << "Input: pt1=(" << pt1.x << "," << pt1.y << ") pt2=(" << pt2.x << "," << pt2.y << ")" << std::endl;
        std::cout << "Cam1 K:\n" << intr1.camera_matrix << std::endl;
        std::cout << "Cam2 K:\n" << intr2.camera_matrix << std::endl;
        std::cout << "R2:\n" << R2 << std::endl;
        std::cout << "T2:\n" << T2 << std::endl;
    }

    std::vector<cv::Point2f> pts1 = {pt1};
    std::vector<cv::Point2f> pts2 = {pt2};

    cv::Mat pts1_undist, pts2_undist;
    cv::undistortPoints(pts1, pts1_undist, intr1.camera_matrix, intr1.dist_coeffs);
    cv::undistortPoints(pts2, pts2_undist, intr2.camera_matrix, intr2.dist_coeffs);

    if (debug) {
        std::cout << "Undistorted: pts1=" << pts1_undist << " pts2=" << pts2_undist << std::endl;
    }

    cv::Mat P1 = cv::Mat::eye(3, 4, CV_64F);
    cv::Mat P2(3, 4, CV_64F);
    R2.copyTo(P2(cv::Rect(0, 0, 3, 3)));
    T2.copyTo(P2(cv::Rect(3, 0, 1, 3)));

    if (debug) {
        std::cout << "P1:\n" << P1 << std::endl;
        std::cout << "P2:\n" << P2 << std::endl;
    }

    cv::Mat points4d;
    cv::triangulatePoints(P1, P2, pts1_undist, pts2_undist, points4d);

    if (debug) {
        std::cout << "4D point shape: " << points4d.rows << "x" << points4d.cols
                  << " type=" << points4d.type() << " (CV_64F=" << CV_64F << ", CV_32F=" << CV_32F << ")" << std::endl;
        std::cout << "4D point: " << points4d.t() << std::endl;
    }

    // Convert to CV_64F if needed
    cv::Mat pts4d_64f;
    if (points4d.type() == CV_32F) {
        points4d.convertTo(pts4d_64f, CV_64F);
    } else {
        pts4d_64f = points4d;
    }

    double x = pts4d_64f.at<double>(0, 0);
    double y = pts4d_64f.at<double>(1, 0);
    double z = pts4d_64f.at<double>(2, 0);
    double w = pts4d_64f.at<double>(3, 0);

    if (debug) {
        std::cout << "Components: x=" << x << " y=" << y << " z=" << z << " w=" << w << std::endl;
    }

    if (std::abs(w) < 1e-10) {
        if (debug) std::cout << "W too small: " << w << std::endl;
        return cv::Point3f(0, 0, 0);
    }

    cv::Point3f result(
        static_cast<float>(x / w),
        static_cast<float>(y / w),
        static_cast<float>(z / w)
    );

    if (debug) {
        std::cout << "Result: (" << result.x << ", " << result.y << ", " << result.z << ")" << std::endl;
    }

    return result;
}

std::vector<std::pair<int, int>> Reconstruction::matchPoses(
    const std::vector<Skeleton2D>& poses1,
    const std::vector<Skeleton2D>& poses2,
    int cam1_id, int cam2_id) {

    if (poses1.empty() || poses2.empty()) {
        return {};
    }

    int n1 = static_cast<int>(poses1.size());
    int n2 = static_cast<int>(poses2.size());
    std::vector<std::vector<float>> cost_matrix(n1, std::vector<float>(n2, 1000.0f));

    static int debug_counter = 0;
    bool debug_this_frame = (++debug_counter % 30 == 0);

    for (int i = 0; i < n1; ++i) {
        for (int j = 0; j < n2; ++j) {
            int triangulated_count = 0;
            float sum_z = 0;
            for (int k = 0; k < NUM_KEYPOINTS; ++k) {
                if (poses1[i].keypoints[k].confidence > 0.3f &&
                    poses2[j].keypoints[k].confidence > 0.3f) {
                    cv::Point2f pt1(poses1[i].keypoints[k].x, poses1[i].keypoints[k].y);
                    cv::Point2f pt2(poses2[j].keypoints[k].x, poses2[j].keypoints[k].y);
                    cv::Point3f pt3d = triangulatePoint(pt1, pt2, cam1_id, cam2_id);
                    sum_z += pt3d.z;
                    if (pt3d.z > 100.0f && pt3d.z < 10000.0f) {
                        ++triangulated_count;
                    }
                }
            }
            cost_matrix[i][j] = 1000.0f - triangulated_count * 50.0f;

            if (debug_this_frame && i == 0 && j == 0) {
                std::cout << "  Pair (0,0): " << triangulated_count << " valid keypoints, avg Z: "
                          << (triangulated_count > 0 ? sum_z / triangulated_count : 0)
                          << " (sum_z=" << sum_z << ")" << std::endl;

                // Print first keypoint Z for debugging
                for (int k = 0; k < NUM_KEYPOINTS; ++k) {
                    if (poses1[i].keypoints[k].confidence > 0.3f &&
                        poses2[j].keypoints[k].confidence > 0.3f) {
                        cv::Point2f p1(poses1[i].keypoints[k].x, poses1[i].keypoints[k].y);
                        cv::Point2f p2(poses2[j].keypoints[k].x, poses2[j].keypoints[k].y);
                        cv::Point3f pt3d = triangulatePoint(p1, p2, cam1_id, cam2_id);
                        std::cout << "    Keypoint " << k << ": pt1=(" << p1.x << "," << p1.y
                                  << ") pt2=(" << p2.x << "," << p2.y << ") -> Z=" << pt3d.z << std::endl;
                        break;  // Just show first valid keypoint
                    }
                }
            }
        }
    }

    std::vector<std::pair<int, int>> matches;
    std::vector<bool> used1(n1, false);
    std::vector<bool> used2(n2, false);

    for (int iter = 0; iter < std::min(n1, n2); ++iter) {
        float best_cost = std::numeric_limits<float>::max();
        int best_i = -1, best_j = -1;

        for (int i = 0; i < n1; ++i) {
            if (used1[i]) continue;
            for (int j = 0; j < n2; ++j) {
                if (used2[j]) continue;
                if (cost_matrix[i][j] < best_cost) {
                    best_cost = cost_matrix[i][j];
                    best_i = i;
                    best_j = j;
                }
            }
        }

        if (best_i >= 0 && best_cost < 850.0f) {
            matches.emplace_back(best_i, best_j);
            used1[best_i] = true;
            used2[best_j] = true;
        } else {
            break;
        }
    }

    return matches;
}

Skeleton3D Reconstruction::triangulate(
    const Skeleton2D& pose1,
    const Skeleton2D& pose2,
    int cam1_id, int cam2_id) {

    Skeleton3D result;
    result.original_bbox = pose1.bbox;

    for (int k = 0; k < NUM_KEYPOINTS; ++k) {
        if (pose1.keypoints[k].confidence > 0.3f &&
            pose2.keypoints[k].confidence > 0.3f) {

            cv::Point2f pt1(pose1.keypoints[k].x, pose1.keypoints[k].y);
            cv::Point2f pt2(pose2.keypoints[k].x, pose2.keypoints[k].y);

            result.keypoints_3d[k] = triangulatePoint(pt1, pt2, cam1_id, cam2_id);
            result.keypoints_conf[k] = std::min(
                pose1.keypoints[k].confidence,
                pose2.keypoints[k].confidence
            );
        } else {
            result.keypoints_3d[k] = cv::Point3f(0, 0, 0);
            result.keypoints_conf[k] = 0.0f;
        }
    }

    return result;
}

}  // namespace pose3d
