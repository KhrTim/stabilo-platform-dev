#include "capture/multi_camera.hpp"
#include <chrono>
#include <iostream>

namespace pose3d {

MultiCamera::~MultiCamera() {
    close();
}

bool MultiCamera::open(const std::vector<int>& camera_ids, int width, int height, int fps) {
    close();
    camera_ids_ = camera_ids;
    width_ = width;
    height_ = height;

    // Try backends in order of preference (platform-specific)
#ifdef _WIN32
    const int backends[] = {cv::CAP_DSHOW, cv::CAP_ANY};
#else
    const int backends[] = {cv::CAP_V4L2, cv::CAP_ANY};
#endif

    for (int cam_id : camera_ids) {
        cv::VideoCapture cap;
        bool opened = false;

        for (int backend : backends) {
            cap.open(cam_id, backend);
            if (cap.isOpened()) {
                // Try to actually read a frame to verify it works
                cap.set(cv::CAP_PROP_FRAME_WIDTH, width);
                cap.set(cv::CAP_PROP_FRAME_HEIGHT, height);
                cap.set(cv::CAP_PROP_FPS, fps);

                cv::Mat test_frame;
                if (cap.read(test_frame) && !test_frame.empty()) {
                    opened = true;
                    break;
                }
                cap.release();
            }
        }

        if (!opened) {
            std::cerr << "Failed to open camera " << cam_id << std::endl;
            close();
            return false;
        }

        captures_.push_back(std::move(cap));
    }

    // Warm up cameras
    for (int i = 0; i < 5; ++i) {
        for (auto& cap : captures_) {
            cap.grab();
        }
    }

    return true;
}

void MultiCamera::close() {
    for (auto& cap : captures_) {
        cap.release();
    }
    captures_.clear();
    camera_ids_.clear();
}

std::optional<std::vector<Frame>> MultiCamera::capture() {
    if (captures_.empty()) {
        return std::nullopt;
    }

    for (auto& cap : captures_) {
        if (!cap.grab()) {
            return std::nullopt;
        }
    }

    auto now = std::chrono::system_clock::now();
    auto timestamp = std::chrono::duration_cast<std::chrono::milliseconds>(
        now.time_since_epoch()).count();

    std::vector<Frame> frames;
    frames.reserve(captures_.size());

    for (size_t i = 0; i < captures_.size(); ++i) {
        Frame frame;
        if (!captures_[i].retrieve(frame.image)) {
            return std::nullopt;
        }
        frame.camera_id = camera_ids_[i];
        frame.timestamp_ms = timestamp;
        frames.push_back(std::move(frame));
    }

    return frames;
}

}  // namespace pose3d
