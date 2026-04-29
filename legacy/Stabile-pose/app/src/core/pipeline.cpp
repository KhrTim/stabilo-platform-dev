#include "core/pipeline.hpp"
#include "capture/multi_camera.hpp"
#include <opencv2/highgui.hpp>
#include <opencv2/imgproc.hpp>
#include <chrono>
#include <iostream>

namespace pose3d {

Pipeline::Pipeline() = default;
Pipeline::~Pipeline() = default;

void Pipeline::setDetector(DetectorPtr detector) {
    detector_ = std::move(detector);
}

void Pipeline::addPreProcessor(PreProcessorPtr processor) {
    preprocessors_.push_back(std::move(processor));
}

void Pipeline::addPostProcessor(PostProcessorPtr processor) {
    postprocessors_.push_back(std::move(processor));
}

void Pipeline::addPublisher(PublisherPtr publisher) {
    publishers_.push_back(std::move(publisher));
}

void Pipeline::setCaptureSource(std::unique_ptr<ICaptureSource> capture_source) {
    capture_source_ = std::move(capture_source);
}

bool Pipeline::initialize(const std::vector<int>& camera_ids,
                          const std::string& calibration_path,
                          int width, int height) {
    if (!detector_) {
        std::cerr << "No detector set" << std::endl;
        return false;
    }

    calibration_ = std::make_unique<CalibrationData>();
    if (!calibration_->loadFromJson(calibration_path)) {
        std::cerr << "Failed to load calibration from " << calibration_path << std::endl;
        return false;
    }

    reconstruction_ = std::make_unique<Reconstruction>(*calibration_);

    // Create MultiCamera by default if no custom source was set
    if (!capture_source_) {
        auto camera = std::make_unique<MultiCamera>();
        if (!camera->open(camera_ids, width, height)) {
            std::cerr << "Failed to open cameras" << std::endl;
            return false;
        }
        capture_source_ = std::move(camera);
    }

    return true;
}

void Pipeline::processFrame() {
    auto frames_opt = capture_source_->capture();
    if (!frames_opt) {
        return;
    }

    std::vector<Frame> frames = std::move(*frames_opt);

    for (auto& frame : frames) {
        for (auto& preprocessor : preprocessors_) {
            frame = preprocessor->process(frame);
        }
    }

    auto poses_per_camera = detector_->detectBatch(frames);

    // Draw detections on camera feeds and display
    std::vector<cv::Mat> display_frames;
    for (size_t i = 0; i < frames.size(); ++i) {
        cv::Mat display = frames[i].image.clone();

        // Draw detected poses
        if (i < poses_per_camera.size()) {
            for (const auto& pose : poses_per_camera[i]) {
                // Draw keypoints
                for (int k = 0; k < NUM_KEYPOINTS; ++k) {
                    if (pose.keypoints[k].confidence > 0.3f) {
                        cv::circle(display,
                            cv::Point(static_cast<int>(pose.keypoints[k].x),
                                     static_cast<int>(pose.keypoints[k].y)),
                            4, cv::Scalar(0, 255, 0), -1);
                    }
                }
            }
            cv::putText(display, "Cam " + std::to_string(frames[i].camera_id) +
                       " - " + std::to_string(poses_per_camera[i].size()) + " person(s)",
                       cv::Point(10, 30), cv::FONT_HERSHEY_SIMPLEX, 0.7,
                       cv::Scalar(0, 255, 0), 2);
        }
        display_frames.push_back(display);
    }

    // Stack frames vertically and show
    if (!display_frames.empty()) {
        cv::Mat combined;
        cv::vconcat(display_frames, combined);

        // Resize if too large
        if (combined.rows > 900) {
            float scale = 900.0f / combined.rows;
            cv::resize(combined, combined, cv::Size(), scale, scale);
        }
        cv::imshow("Camera Feeds", combined);
    }

    std::vector<Skeleton3D> skeletons;

    if (frames.size() >= 2 && poses_per_camera.size() >= 2) {
        int cam1 = frames[0].camera_id;
        int cam2 = frames[1].camera_id;

        // Debug: show detection counts
        if (frame_count_ % 30 == 0) {
            std::cout << "Cam" << cam1 << ": " << poses_per_camera[0].size()
                      << " poses, Cam" << cam2 << ": " << poses_per_camera[1].size()
                      << " poses" << std::endl;
        }

        auto matches = reconstruction_->matchPoses(
            poses_per_camera[0], poses_per_camera[1], cam1, cam2);

        // Debug: show match results
        if (frame_count_ % 30 == 0) {
            std::cout << "Matches: " << matches.size() << std::endl;
        }

        for (const auto& [i, j] : matches) {
            Skeleton3D skeleton = reconstruction_->triangulate(
                poses_per_camera[0][i], poses_per_camera[1][j], cam1, cam2);
            skeleton.id = static_cast<int>(skeletons.size());

            for (auto& postprocessor : postprocessors_) {
                skeleton = postprocessor->process(skeleton);
            }

            skeletons.push_back(skeleton);
        }
    }

    PublishData data;
    data.timestamp_ms = frames.empty() ? 0.0 : frames[0].timestamp_ms;
    data.frame_id = frame_count_;
    data.skeletons = std::move(skeletons);

    for (int cam_id : capture_source_->getCameraIds()) {
        auto [R, T] = calibration_->getCameraPose(cam_id);
        cv::Point3f pos(
            static_cast<float>(T.at<double>(0)),
            static_cast<float>(T.at<double>(1)),
            static_cast<float>(T.at<double>(2))
        );
        data.camera_positions.emplace_back(cam_id, pos);
    }

    for (auto& publisher : publishers_) {
        publisher->publish(data);
    }

    ++frame_count_;
}

void Pipeline::run(std::function<bool(int key)> on_key) {
    running_ = true;

    while (running_) {
        processFrame();

        int key = cv::waitKey(1) & 0xFF;
        if (key == 'q') {
            running_ = false;
        } else if (on_key && !on_key(key)) {
            running_ = false;
        }
    }
}

void Pipeline::stop() {
    running_ = false;
}

}  // namespace pose3d
