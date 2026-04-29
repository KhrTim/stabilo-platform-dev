#pragma once

#include "interfaces/i_publisher.hpp"
#include <opencv2/core.hpp>

namespace pose3d {

class Visualizer : public IPublisher {
public:
    Visualizer(int width = 800, int height = 600);
    ~Visualizer() override = default;

    void publish(const PublishData& data) override;
    std::string name() const override { return "Visualizer"; }

    void setViewAngles(float azimuth, float elevation);
    cv::Mat getLastImage() const { return last_image_.clone(); }

private:
    cv::Point project3D(const cv::Point3f& pt, const cv::Point3f& camera_pos,
                        const cv::Point3f& look_at);
    void drawSkeleton(cv::Mat& img, const Skeleton3D& skeleton,
                      const cv::Point3f& camera_pos, const cv::Point3f& look_at,
                      const cv::Scalar& color);
    void drawAxes(cv::Mat& img, const cv::Point3f& camera_pos,
                  const cv::Point3f& look_at);
    void drawGroundPlane(cv::Mat& img, const cv::Point3f& camera_pos,
                         const cv::Point3f& look_at);

    int width_;
    int height_;
    float azimuth_ = -60.0f;   // Looking from front-right (Blender-like)
    float elevation_ = 30.0f;  // Looking down from above
    cv::Mat last_image_;
};

}  // namespace pose3d
