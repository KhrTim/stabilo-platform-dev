#pragma once

#include "core/types.hpp"
#include "interfaces/i_capture_source.hpp"
#include <opencv2/videoio.hpp>
#include <optional>
#include <vector>
#include <string>
#include <map>

namespace pose3d {

/**
 * Video stub for testing multi-camera pipeline with pre-recorded videos.
 *
 * Provides same interface as MultiCamera but reads from video files instead
 * of live cameras. Useful for testing with datasets like MPI-INF-3DHP.
 *
 * Usage:
 *   VideoStub stub;
 *   std::map<int, std::string> video_map = {
 *       {0, "test/datasets/mpi_inf_3dhp/S1/Seq1/imageSequence/video_5.avi"},
 *       {1, "test/datasets/mpi_inf_3dhp/S1/Seq1/imageSequence/video_8.avi"}
 *   };
 *   stub.open(video_map, 640, 480);
 *   auto frames = stub.capture();
 */
class VideoStub : public ICaptureSource {
public:
    VideoStub() = default;
    ~VideoStub() override;

    /**
     * Open video files mapped to camera IDs.
     *
     * @param video_map Map of camera_id -> video_file_path
     * @param width Target frame width (videos will be resized)
     * @param height Target frame height
     * @param loop If true, loop videos when they reach the end
     * @return true if all videos opened successfully
     */
    bool open(const std::map<int, std::string>& video_map,
              int width = 640, int height = 480, bool loop = true);

    void close() override;

    /**
     * Capture synchronized frames from all videos.
     * Uses grab/retrieve pattern like MultiCamera.
     *
     * @return Vector of frames or nullopt on failure
     */
    std::optional<std::vector<Frame>> capture() override;

    const std::vector<int>& getCameraIds() const override { return camera_ids_; }
    bool isOpened() const override { return !videos_.empty(); }

    /**
     * Get frame count for a specific camera video.
     * @return Total number of frames in video, or 0 if invalid camera_id
     */
    int getFrameCount(int camera_id) const;

    /**
     * Get current frame position for a specific camera video.
     * @return Current frame number, or 0 if invalid camera_id
     */
    int getCurrentFrame(int camera_id) const;

private:
    struct VideoInfo {
        cv::VideoCapture capture;
        std::string path;
        int total_frames;
        int original_width;
        int original_height;
        double fps;
    };

    std::vector<int> camera_ids_;
    std::map<int, VideoInfo> videos_;
    int width_ = 640;
    int height_ = 480;
    bool loop_ = true;

    bool loopVideo(int camera_id);
};

/**
 * Helper function to create VideoStub for MPI-INF-3DHP dataset.
 *
 * @param subject Subject ID (1-8)
 * @param sequence Sequence ID (1-2)
 * @param views Vector of camera view IDs (0-13)
 * @param dataset_dir Root directory of MPI-INF-3DHP dataset
 * @param width Target frame width
 * @param height Target frame height
 * @return Initialized VideoStub or nullopt on failure
 */
std::optional<VideoStub> createMPIStub(
    int subject, int sequence,
    const std::vector<int>& views,
    const std::string& dataset_dir = "test/datasets/mpi_inf_3dhp",
    int width = 640, int height = 480);

}  // namespace pose3d
