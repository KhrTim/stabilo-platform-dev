#include "publishers/visualizer.hpp"
#include <opencv2/imgproc.hpp>
#include <cmath>
#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

namespace pose3d {

Visualizer::Visualizer(int width, int height)
    : width_(width), height_(height) {}

void Visualizer::setViewAngles(float azimuth, float elevation) {
    azimuth_ = azimuth;
    elevation_ = elevation;
}

cv::Point Visualizer::project3D(const cv::Point3f& pt, const cv::Point3f& camera_pos,
                                 const cv::Point3f& look_at) {
    cv::Point3f forward = look_at - camera_pos;
    float dist = std::sqrt(forward.dot(forward));
    forward = forward * (1.0f / dist);

    cv::Point3f world_up(0, 0, 1);
    cv::Point3f right = forward.cross(world_up);
    float right_len = std::sqrt(right.dot(right));
    if (right_len > 1e-6f) {
        right = right * (1.0f / right_len);
    }
    cv::Point3f up = right.cross(forward);

    cv::Point3f rel = pt - camera_pos;
    float z = rel.dot(forward);
    if (z < 100.0f) z = 100.0f;

    float focal = 1000.0f;
    float x = rel.dot(right) * focal / z;
    float y = -rel.dot(up) * focal / z;

    return cv::Point(static_cast<int>(width_ / 2 + x),
                     static_cast<int>(height_ / 2 + y));
}

void Visualizer::drawSkeleton(cv::Mat& img, const Skeleton3D& skeleton,
                               const cv::Point3f& camera_pos,
                               const cv::Point3f& look_at,
                               const cv::Scalar& color) {
    std::vector<cv::Point> projected(NUM_KEYPOINTS);
    std::vector<bool> valid(NUM_KEYPOINTS, false);

    for (int i = 0; i < NUM_KEYPOINTS; ++i) {
        if (skeleton.keypoints_conf[i] > 0.3f) {
            projected[i] = project3D(skeleton.keypoints_3d[i], camera_pos, look_at);
            valid[i] = true;
        }
    }

    for (const auto& [i, j] : SKELETON_CONNECTIONS) {
        if (valid[i] && valid[j]) {
            cv::line(img, projected[i], projected[j], color, 2);
        }
    }

    for (int i = 0; i < NUM_KEYPOINTS; ++i) {
        if (valid[i]) {
            cv::circle(img, projected[i], 4, color, -1);
        }
    }
}

void Visualizer::drawGroundPlane(cv::Mat& img, const cv::Point3f& camera_pos,
                                   const cv::Point3f& look_at) {
    // Draw ground plane grid at Z=0
    float world_size = 3000.0f;
    int grid_lines = 10;
    float step = world_size / grid_lines;

    cv::Scalar grid_color(80, 80, 80);  // Dark gray

    // Draw grid lines parallel to X-axis
    for (int i = 0; i <= grid_lines; ++i) {
        float y = -world_size/2 + i * step;
        cv::Point p1 = project3D(cv::Point3f(-world_size/2, y, 0), camera_pos, look_at);
        cv::Point p2 = project3D(cv::Point3f(world_size/2, y, 0), camera_pos, look_at);
        cv::line(img, p1, p2, grid_color, 1);
    }

    // Draw grid lines parallel to Y-axis
    for (int i = 0; i <= grid_lines; ++i) {
        float x = -world_size/2 + i * step;
        cv::Point p1 = project3D(cv::Point3f(x, -world_size/2, 0), camera_pos, look_at);
        cv::Point p2 = project3D(cv::Point3f(x, world_size/2, 0), camera_pos, look_at);
        cv::line(img, p1, p2, grid_color, 1);
    }
}

void Visualizer::drawAxes(cv::Mat& img, const cv::Point3f& camera_pos,
                           const cv::Point3f& look_at) {
    // Draw world origin axes
    cv::Point origin = project3D(cv::Point3f(0, 0, 0), camera_pos, look_at);
    cv::Point x_axis = project3D(cv::Point3f(500, 0, 0), camera_pos, look_at);
    cv::Point y_axis = project3D(cv::Point3f(0, 500, 0), camera_pos, look_at);
    cv::Point z_axis = project3D(cv::Point3f(0, 0, 500), camera_pos, look_at);

    // X-axis in red, Y-axis in green, Z-axis in blue
    cv::line(img, origin, x_axis, cv::Scalar(0, 0, 255), 3);
    cv::line(img, origin, y_axis, cv::Scalar(0, 255, 0), 3);
    cv::line(img, origin, z_axis, cv::Scalar(255, 0, 0), 3);

    cv::putText(img, "X", x_axis, cv::FONT_HERSHEY_SIMPLEX, 0.7, cv::Scalar(0, 0, 255), 2);
    cv::putText(img, "Y", y_axis, cv::FONT_HERSHEY_SIMPLEX, 0.7, cv::Scalar(0, 255, 0), 2);
    cv::putText(img, "Z", z_axis, cv::FONT_HERSHEY_SIMPLEX, 0.7, cv::Scalar(255, 0, 0), 2);
}

void Visualizer::publish(const PublishData& data) {
    cv::Mat img(height_, width_, CV_8UC3, cv::Scalar(30, 30, 30));

    // Camera orbits around world origin (0,0,0) at fixed distance
    float cam_dist = 3000.0f;
    float rad_azim = azimuth_ * M_PI / 180.0f;
    float rad_elev = elevation_ * M_PI / 180.0f;

    cv::Point3f camera_pos(
        cam_dist * std::sin(rad_azim) * std::cos(rad_elev),
        -cam_dist * std::cos(rad_azim) * std::cos(rad_elev),
        cam_dist * std::sin(rad_elev) + 1000.0f  // Elevated above ground
    );
    cv::Point3f look_at(0, 0, 500);  // Look at world center, slightly above ground

    // Compute camera centroid for absolute world coordinates
    cv::Point3f centroid(0, 0, 0);
    if (!data.camera_positions.empty()) {
        for (const auto& [id, pos] : data.camera_positions) {
            centroid += pos;
        }
        centroid *= (1.0f / data.camera_positions.size());
    }

    // Draw scene elements in order (back to front)
    drawGroundPlane(img, camera_pos, look_at);
    drawAxes(img, camera_pos, look_at);

    // Draw skeletons with cyan color (shifted to absolute world center)
    cv::Scalar skeleton_color(255, 255, 0);  // Cyan in BGR
    for (const auto& skeleton : data.skeletons) {
        // Create shifted skeleton
        Skeleton3D shifted_skeleton = skeleton;
        for (int i = 0; i < NUM_KEYPOINTS; ++i) {
            shifted_skeleton.keypoints_3d[i] = skeleton.keypoints_3d[i] - centroid;
        }
        drawSkeleton(img, shifted_skeleton, camera_pos, look_at, skeleton_color);
    }

    // Draw camera positions as yellow triangles (centered on world origin)
    for (const auto& [id, pos] : data.camera_positions) {
        cv::Point3f centered_pos = pos - centroid;
        cv::Point cam_pt = project3D(centered_pos, camera_pos, look_at);

        // Draw triangle pointing down
        std::vector<cv::Point> triangle = {
            cam_pt + cv::Point(0, -10),
            cam_pt + cv::Point(-8, 8),
            cam_pt + cv::Point(8, 8)
        };
        cv::fillConvexPoly(img, triangle, cv::Scalar(0, 255, 255));  // Yellow
        cv::polylines(img, triangle, true, cv::Scalar(0, 0, 0), 2);   // Black outline

        cv::putText(img, "Cam" + std::to_string(id), cam_pt + cv::Point(12, 5),
                    cv::FONT_HERSHEY_SIMPLEX, 0.5, cv::Scalar(0, 255, 255), 2);
    }

    // Add title
    cv::putText(img, "3D Scene (World Coordinates)", cv::Point(10, 30),
                cv::FONT_HERSHEY_SIMPLEX, 0.8, cv::Scalar(255, 255, 255), 2);

    last_image_ = img;
}

}  // namespace pose3d
