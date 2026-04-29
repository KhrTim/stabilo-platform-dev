#include "capture/video_stub.hpp"
#include <opencv2/imgproc.hpp>
#include <iostream>
#include <filesystem>
#include <algorithm>
#include <chrono>

namespace fs = std::filesystem;

namespace pose3d {

VideoStub::~VideoStub() {
    close();
}

bool VideoStub::open(const std::map<int, std::string>& video_map,
                     int width, int height, bool loop) {
    close();
    width_ = width;
    height_ = height;
    loop_ = loop;

    std::cout << "\n" << std::string(60, '=') << "\n";
    std::cout << "VIDEO STUB - Using dataset videos instead of cameras\n";
    std::cout << std::string(60, '=') << "\n";

    for (const auto& [cam_id, video_path] : video_map) {
        if (!fs::exists(video_path)) {
            std::cerr << "Video file not found: " << video_path << std::endl;
            close();
            return false;
        }

        cv::VideoCapture cap(video_path);
        if (!cap.isOpened()) {
            std::cerr << "Failed to open video: " << video_path << std::endl;
            close();
            return false;
        }

        VideoInfo info;
        info.capture = std::move(cap);
        info.path = video_path;
        info.total_frames = static_cast<int>(info.capture.get(cv::CAP_PROP_FRAME_COUNT));
        info.original_width = static_cast<int>(info.capture.get(cv::CAP_PROP_FRAME_WIDTH));
        info.original_height = static_cast<int>(info.capture.get(cv::CAP_PROP_FRAME_HEIGHT));
        info.fps = info.capture.get(cv::CAP_PROP_FPS);

        std::cout << "Camera " << cam_id << " -> " << video_path << "\n";
        std::cout << "  Resolution: " << info.original_width << "x" << info.original_height << "\n";
        std::cout << "  FPS: " << info.fps << "\n";
        std::cout << "  Total frames: " << info.total_frames << "\n";

        camera_ids_.push_back(cam_id);
        videos_[cam_id] = std::move(info);
    }

    // Sort camera IDs for consistent ordering
    std::sort(camera_ids_.begin(), camera_ids_.end());

    std::cout << std::string(60, '=') << "\n\n";

    return true;
}

void VideoStub::close() {
    for (auto& [cam_id, info] : videos_) {
        info.capture.release();
    }
    videos_.clear();
    camera_ids_.clear();
}

bool VideoStub::loopVideo(int camera_id) {
    auto it = videos_.find(camera_id);
    if (it == videos_.end()) {
        return false;
    }

    auto& info = it->second;
    info.capture.set(cv::CAP_PROP_POS_FRAMES, 0);

    std::cout << "Looping video for camera " << camera_id << std::endl;
    return true;
}

std::optional<std::vector<Frame>> VideoStub::capture() {
    if (videos_.empty()) {
        return std::nullopt;
    }

    // Grab phase - trigger all video reads
    for (int cam_id : camera_ids_) {
        auto& info = videos_[cam_id];

        if (!info.capture.grab()) {
            // Try to loop if enabled
            if (loop_) {
                if (!loopVideo(cam_id)) {
                    return std::nullopt;
                }
                if (!info.capture.grab()) {
                    return std::nullopt;
                }
            } else {
                return std::nullopt;
            }
        }
    }

    // Retrieve phase - get frame data
    auto now = std::chrono::system_clock::now();
    auto timestamp = std::chrono::duration_cast<std::chrono::milliseconds>(
        now.time_since_epoch()).count();

    std::vector<Frame> frames;
    frames.reserve(camera_ids_.size());

    for (int cam_id : camera_ids_) {
        auto& info = videos_[cam_id];

        Frame frame;
        cv::Mat raw_frame;

        if (!info.capture.retrieve(raw_frame)) {
            return std::nullopt;
        }

        // Resize if necessary
        if (raw_frame.cols != width_ || raw_frame.rows != height_) {
            cv::resize(raw_frame, frame.image, cv::Size(width_, height_));
        } else {
            frame.image = raw_frame;
        }

        frame.camera_id = cam_id;
        frame.timestamp_ms = timestamp;

        frames.push_back(std::move(frame));
    }

    return frames;
}

int VideoStub::getFrameCount(int camera_id) const {
    auto it = videos_.find(camera_id);
    if (it == videos_.end()) {
        return 0;
    }
    return it->second.total_frames;
}

int VideoStub::getCurrentFrame(int camera_id) const {
    auto it = videos_.find(camera_id);
    if (it == videos_.end()) {
        return 0;
    }
    return static_cast<int>(it->second.capture.get(cv::CAP_PROP_POS_FRAMES));
}

std::optional<VideoStub> createMPIStub(
    int subject, int sequence,
    const std::vector<int>& views,
    const std::string& dataset_dir,
    int width, int height) {

    fs::path dataset_path(dataset_dir);
    fs::path seq_path = dataset_path / ("S" + std::to_string(subject)) /
                        ("Seq" + std::to_string(sequence)) / "imageSequence";

    if (!fs::exists(seq_path)) {
        std::cerr << "Dataset sequence not found: " << seq_path << std::endl;
        return std::nullopt;
    }

    // Map camera IDs (0, 1, 2, ...) to specified views
    std::map<int, std::string> video_map;
    for (size_t i = 0; i < views.size(); ++i) {
        int view_id = views[i];
        fs::path video_file = seq_path / ("video_" + std::to_string(view_id) + ".avi");

        if (!fs::exists(video_file)) {
            std::cerr << "Video file not found: " << video_file << std::endl;
            return std::nullopt;
        }

        video_map[static_cast<int>(i)] = video_file.string();
    }

    VideoStub stub;
    if (!stub.open(video_map, width, height, true)) {
        return std::nullopt;
    }

    return stub;
}

}  // namespace pose3d
