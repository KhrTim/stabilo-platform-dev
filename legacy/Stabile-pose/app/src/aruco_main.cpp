// Must be defined before any system headers on MSVC to expose M_PI
#define _USE_MATH_DEFINES

/**
 * aruco_pose – Live multi-camera ArUco marker 3D pose estimation
 *
 * Classical CV only: no ONNX Runtime, no deep learning.
 * Detects ArUco markers (DICT_4X4_50) on four body landmarks, triangulates
 * their 3D positions from two or more calibrated cameras, and renders a
 * live 3D view using OpenCV perspective projection.
 *
 * Marker IDs:
 *   0 – Left Shoulder
 *   1 – Right Shoulder
 *   2 – Throat
 *   3 – Belly
 *
 * Usage:
 *   aruco_pose --cameras 0 1
 *   aruco_pose --cameras 0 1 --width 640 --height 480 --z-offset -1500
 *
 * Keyboard controls:
 *   q     – quit
 *   3     – toggle 3D view
 *   a / d – rotate azimuth
 *   w / z – rotate elevation
 *
 * Requires calibration.json produced by:
 *   convert-to-json --cameras 0 1
 */

#include "calibration/calibration_data.hpp"
#include "capture/multi_camera.hpp"

// OpenCV 4.7+ moved aruco from contrib to objdetect in the main repo.
// Support both: pre-built OpenCV (objdetect) and Linux distro packages (contrib).
#include <opencv2/opencv.hpp>
#if CV_VERSION_MAJOR > 4 || (CV_VERSION_MAJOR == 4 && CV_VERSION_MINOR >= 7)
#include <opencv2/objdetect/aruco_detector.hpp>
#include <opencv2/objdetect/aruco_dictionary.hpp>
#else
#include <opencv2/aruco.hpp>
#endif
#include <opencv2/calib3d.hpp>
#include <opencv2/highgui.hpp>
#include <opencv2/imgproc.hpp>

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <iostream>
#include <map>
#include <optional>
#include <string>
#include <vector>

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

constexpr int NUM_MARKERS = 4;
static const std::array<int, NUM_MARKERS> MARKER_IDS = {0, 1, 2, 3};
static const std::array<const char*, NUM_MARKERS> MARKER_NAMES = {
    "L.Shoulder", "R.Shoulder", "Throat", "Belly"
};

// (a, b) pairs forming the torso diamond
static const std::array<std::pair<int,int>, 6> CONNECTIONS = {{
    {0, 1}, {0, 2}, {1, 2}, {0, 3}, {1, 3}, {2, 3}
}};

// BGR colours per marker
static const std::array<cv::Scalar, NUM_MARKERS> MARKER_COLORS = {{
    cv::Scalar(255, 180,   0),   // 0 L.Shoulder – cyan
    cv::Scalar(  0, 150, 255),   // 1 R.Shoulder – orange
    cv::Scalar( 80, 220,  80),   // 2 Throat     – green
    cv::Scalar(200,   0, 200),   // 3 Belly      – purple
}};

// ---------------------------------------------------------------------------
// Triangulation helper
// ---------------------------------------------------------------------------

/**
 * Triangulate a 3D point from two 2D correspondences.
 *
 * pt1 / pt2 are image-space (distorted) coordinates.
 * K1/D1, K2/D2 are intrinsics for camera 1 and camera 2.
 * R, T transform points from camera-1 frame to camera-2 frame.
 *
 * Returns the 3D point in camera-1 (world) coordinates.
 */
static cv::Point3f triangulatePoint(
    const cv::Point2f& pt1, const cv::Point2f& pt2,
    const cv::Mat& K1, const cv::Mat& D1,
    const cv::Mat& K2, const cv::Mat& D2,
    const cv::Mat& R,  const cv::Mat& T)
{
    // Undistort
    std::vector<cv::Point2f> pts1_in  = {pt1};
    std::vector<cv::Point2f> pts2_in  = {pt2};
    std::vector<cv::Point2f> pts1_out, pts2_out;
    cv::undistortPoints(pts1_in, pts1_out, K1, D1, cv::noArray(), K1);
    cv::undistortPoints(pts2_in, pts2_out, K2, D2, cv::noArray(), K2);

    // Projection matrices
    cv::Mat P1 = K1 * cv::Mat::eye(3, 4, CV_64F);           // [I | 0]
    cv::Mat Rt;
    cv::hconcat(R, T, Rt);
    cv::Mat P2 = K2 * Rt;                                    // [R | T]

    cv::Mat pts4D;
    std::vector<cv::Point2f> p1v = {pts1_out[0]};
    std::vector<cv::Point2f> p2v = {pts2_out[0]};
    cv::triangulatePoints(P1, P2, p1v, p2v, pts4D);

    float w = pts4D.at<float>(3, 0);
    return {
        pts4D.at<float>(0, 0) / w,
        pts4D.at<float>(1, 0) / w,
        pts4D.at<float>(2, 0) / w
    };
}

// ---------------------------------------------------------------------------
// 3-D perspective renderer
// ---------------------------------------------------------------------------

struct View3D {
    float azim_deg = 45.0f;
    float elev_deg = 30.0f;
    int   width    = 480;
    int   height   = 480;
};

/** Simple perspective projection of a world point onto the 3D canvas. */
static cv::Point project(
    const cv::Point3f& p,
    const cv::Point3f& cam_pos,
    const cv::Point3f& look_at,
    float fov,
    int img_w, int img_h)
{
    // Forward vector
    cv::Point3f fwd  = look_at - cam_pos;
    float fwd_len = std::sqrt(fwd.x*fwd.x + fwd.y*fwd.y + fwd.z*fwd.z);
    if (fwd_len < 1e-6f) return {img_w/2, img_h/2};
    fwd = fwd * (1.0f / fwd_len);

    // Right vector (up = world Z)
    cv::Point3f world_up{0, 0, 1};
    cv::Point3f right = fwd.cross(world_up);
    float rlen = std::sqrt(right.x*right.x + right.y*right.y + right.z*right.z);
    if (rlen < 1e-6f) { world_up = {0, 1, 0}; right = fwd.cross(world_up); rlen = std::sqrt(right.x*right.x + right.y*right.y + right.z*right.z); }
    right = right * (1.0f / rlen);

    cv::Point3f up = right.cross(fwd);

    cv::Point3f rel = p - cam_pos;
    float x_cam = rel.dot(right);
    float y_cam = rel.dot(up);
    float z_cam = rel.dot(fwd);

    if (z_cam < 1.0f) return {-9999, -9999};   // behind camera

    float scale = (img_w / (2.0f * std::tan(fov * 0.5f * static_cast<float>(M_PI) / 180.0f))) / z_cam;
    int sx = static_cast<int>(img_w  / 2 + x_cam * scale);
    int sy = static_cast<int>(img_h  / 2 - y_cam * scale);
    return {sx, sy};
}

static cv::Mat render3D(
    const std::array<std::optional<cv::Point3f>, NUM_MARKERS>& live,
    const std::array<std::optional<cv::Point3f>, NUM_MARKERS>& last_known,
    const View3D& view)
{
    cv::Mat img(view.height, view.width, CV_8UC3, cv::Scalar(30, 30, 46));

    // Resolve display positions
    std::array<std::optional<cv::Point3f>, NUM_MARKERS> pts;
    std::array<bool, NUM_MARKERS> is_lost;
    for (int i = 0; i < NUM_MARKERS; ++i) {
        if (live[i]) {
            pts[i]     = live[i];
            is_lost[i] = false;
        } else if (last_known[i]) {
            pts[i]     = last_known[i];
            is_lost[i] = true;
        } else {
            is_lost[i] = true;
        }
    }

    // Compute centre for camera look-at
    cv::Point3f centre{0, 0, 0};
    int cnt = 0;
    for (int i = 0; i < NUM_MARKERS; ++i) {
        if (pts[i]) { centre += *pts[i]; ++cnt; }
    }
    if (cnt > 0) centre *= (1.0f / cnt);

    // Camera position
    const float dist = 1500.0f;
    float azim_r = view.azim_deg * static_cast<float>(M_PI) / 180.0f;
    float elev_r = view.elev_deg * static_cast<float>(M_PI) / 180.0f;
    cv::Point3f cam_pos{
        centre.x + dist * std::cos(elev_r) * std::sin(azim_r),
        centre.y - dist * std::cos(elev_r) * std::cos(azim_r),
        centre.z + dist * std::sin(elev_r)
    };

    auto proj = [&](const cv::Point3f& p) {
        return project(p, cam_pos, centre, 60.0f, view.width, view.height);
    };

    // Draw axes (small, centred)
    {
        float ax_len = 120.0f;
        auto o = proj(centre);
        auto px = proj(centre + cv::Point3f{ax_len, 0, 0});
        auto py = proj(centre + cv::Point3f{0, ax_len, 0});
        auto pz = proj(centre + cv::Point3f{0, 0, ax_len});
        if (o.x > 0) {
            cv::line(img, o, px, cv::Scalar(80, 80, 200), 1);
            cv::line(img, o, py, cv::Scalar(80, 200, 80), 1);
            cv::line(img, o, pz, cv::Scalar(200, 80, 80), 1);
            cv::putText(img, "X", px, cv::FONT_HERSHEY_SIMPLEX, 0.35, cv::Scalar(80, 80, 200), 1);
            cv::putText(img, "Y", py, cv::FONT_HERSHEY_SIMPLEX, 0.35, cv::Scalar(80, 200, 80), 1);
            cv::putText(img, "Z", pz, cv::FONT_HERSHEY_SIMPLEX, 0.35, cv::Scalar(200, 80, 80), 1);
        }
    }

    // Draw connections
    for (const auto& [a, b] : CONNECTIONS) {
        if (!pts[a] || !pts[b]) continue;
        bool lost = is_lost[a] || is_lost[b];
        auto pa = proj(*pts[a]);
        auto pb = proj(*pts[b]);
        if (pa.x < -100 || pb.x < -100) continue;
        cv::Scalar color = lost ? cv::Scalar(80, 80, 80) : cv::Scalar(200, 150, 80);
        cv::line(img, pa, pb, color, lost ? 1 : 2);
    }

    // Draw marker dots + labels
    for (int i = 0; i < NUM_MARKERS; ++i) {
        if (!pts[i]) continue;
        auto sp = proj(*pts[i]);
        if (sp.x < -100) continue;
        cv::Scalar color = is_lost[i]
            ? cv::Scalar(100, 100, 100)
            : MARKER_COLORS[i];
        cv::circle(img, sp, 7, color, -1);
        cv::circle(img, sp, 9, cv::Scalar(220, 220, 220), 1);
        cv::putText(img, MARKER_NAMES[i],
                    {sp.x + 10, sp.y + 4},
                    cv::FONT_HERSHEY_SIMPLEX, 0.4,
                    is_lost[i] ? cv::Scalar(140, 140, 140) : cv::Scalar(210, 210, 210), 1);
    }

    // View info
    std::string info = "az:" + std::to_string(static_cast<int>(view.azim_deg))
                     + " el:" + std::to_string(static_cast<int>(view.elev_deg));
    cv::putText(img, info, {4, 16}, cv::FONT_HERSHEY_SIMPLEX, 0.4, cv::Scalar(100, 100, 100), 1);

    return img;
}

// ---------------------------------------------------------------------------
// CLI parsing
// ---------------------------------------------------------------------------

struct Config {
    std::vector<int> cameras;
    std::string      calibration = "calibration.json";
    int              width       = 640;
    int              height      = 480;
    float            z_offset    = 0.0f;
    float            marker_size = 50.0f;
};

static void printUsage(const char* argv0)
{
    std::cout
        << "Usage: " << argv0 << " --cameras <id1> <id2> [options]\n\n"
        << "Options:\n"
        << "  --cameras      Camera device IDs (required, e.g. 0 1)\n"
        << "  --calibration  JSON calibration file (default: calibration.json)\n"
        << "  --width        Frame width  (default: 640)\n"
        << "  --height       Frame height (default: 480)\n"
        << "  --z-offset     Z offset in mm (default: 0)\n"
        << "  --marker-size  Marker side length in mm (default: 50)\n"
        << "\nKeyboard: q=quit  3=toggle-3D  a/d=azimuth  w/z=elevation\n";
}

static Config parseArgs(int argc, char** argv)
{
    Config cfg;
    bool cameras_done = false;
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--help" || a == "-h") { printUsage(argv[0]); std::exit(0); }
        else if (a == "--cameras") {
            while (i + 1 < argc && argv[i+1][0] != '-') {
                cfg.cameras.push_back(std::stoi(argv[++i]));
            }
        }
        else if (a == "--calibration" && i + 1 < argc) cfg.calibration = argv[++i];
        else if (a == "--width"       && i + 1 < argc) cfg.width       = std::stoi(argv[++i]);
        else if (a == "--height"      && i + 1 < argc) cfg.height      = std::stoi(argv[++i]);
        else if (a == "--z-offset"    && i + 1 < argc) cfg.z_offset    = std::stof(argv[++i]);
        else if (a == "--marker-size" && i + 1 < argc) cfg.marker_size = std::stof(argv[++i]);
    }
    if (cfg.cameras.size() < 2) {
        std::cerr << "Error: at least 2 cameras required.\n";
        printUsage(argv[0]);
        std::exit(1);
    }
    return cfg;
}

// ---------------------------------------------------------------------------
// Main
// ---------------------------------------------------------------------------

int main(int argc, char** argv)
{
    Config cfg = parseArgs(argc, argv);

    // -- Load calibration --
    pose3d::CalibrationData calib;
    if (!calib.loadFromJson(cfg.calibration)) {
        std::cerr << "Failed to load calibration: " << cfg.calibration << "\n"
                  << "Run: convert-to-json --cameras";
        for (int id : cfg.cameras) std::cerr << " " << id;
        std::cerr << "\n";
        return 1;
    }

    // -- Open cameras --
    pose3d::MultiCamera multicam;
    if (!multicam.open(cfg.cameras, cfg.width, cfg.height)) {
        std::cerr << "Failed to open cameras.\n";
        return 1;
    }

    // -- Pre-fetch calibration per camera --
    // Camera 0 is world origin; others have R, T relative to camera 0.
    std::vector<cv::Mat> Kvec, Dvec, Rvec, Tvec;
    for (int id : cfg.cameras) {
        const auto& intr = calib.getIntrinsic(id);
        Kvec.push_back(intr.camera_matrix.clone());
        Dvec.push_back(intr.dist_coeffs.clone());
        auto [R, T] = calib.getCameraPose(id);
        Rvec.push_back(R);
        Tvec.push_back(T);
    }

    // -- ArUco detector (OpenCV 4.7+ new API) --
    auto aruco_dict = cv::aruco::getPredefinedDictionary(cv::aruco::DICT_4X4_50);
    cv::aruco::DetectorParameters det_params;
    cv::aruco::ArucoDetector detector(aruco_dict, det_params);

    // -- State --
    std::array<std::optional<cv::Point3f>, NUM_MARKERS> last_known;
    std::array<std::optional<cv::Point3f>, NUM_MARKERS> live;

    View3D view3d;
    bool show_3d = true;

    std::cout << "============================================================\n"
              << "ArUco Pose 3D  [C++]\n"
              << "Markers: 0=L.Shoulder  1=R.Shoulder  2=Throat  3=Belly\n"
              << "Keys:    q=quit  3=toggle-3D  a/d=azimuth  w/z=elevation\n"
              << "============================================================\n";

    // -- Main loop --
    while (true) {
        auto frames_opt = multicam.capture();
        if (!frames_opt || frames_opt->empty()) {
            std::cerr << "Capture failed\n";
            break;
        }
        const auto& frames = *frames_opt;
        int n_cams = static_cast<int>(frames.size());

        // Detect ArUco markers in each camera
        std::vector<std::map<int, cv::Point2f>> detections(n_cams);
        for (int ci = 0; ci < n_cams; ++ci) {
            cv::Mat gray;
            cv::cvtColor(frames[ci].image, gray, cv::COLOR_BGR2GRAY);
            std::vector<std::vector<cv::Point2f>> corners;
            std::vector<int> ids;
            std::vector<std::vector<cv::Point2f>> rejected;
            detector.detectMarkers(gray, corners, ids, rejected);
            for (int k = 0; k < static_cast<int>(ids.size()); ++k) {
                int mid = ids[k];
                // Filter to our 4 marker IDs
                bool known = false;
                for (int m : MARKER_IDS) { if (m == mid) { known = true; break; } }
                if (!known) continue;
                float cx = 0, cy = 0;
                for (const auto& pt : corners[k]) { cx += pt.x; cy += pt.y; }
                cx /= 4; cy /= 4;
                detections[ci][mid] = {cx, cy};
            }
        }

        // Triangulate each marker
        std::vector<int> lost_ids;
        for (int mi = 0; mi < NUM_MARKERS; ++mi) {
            int mid = MARKER_IDS[mi];
            // Collect cameras that see this marker
            std::vector<int> seeing;
            for (int ci = 0; ci < n_cams; ++ci) {
                if (detections[ci].count(mid)) seeing.push_back(ci);
            }
            if (seeing.size() < 2) {
                live[mi] = std::nullopt;
                lost_ids.push_back(mid);
                continue;
            }
            int c1 = seeing[0], c2 = seeing[1];
            try {
                cv::Point3f pt3d = triangulatePoint(
                    detections[c1][mid], detections[c2][mid],
                    Kvec[c1], Dvec[c1], Kvec[c2], Dvec[c2],
                    Rvec[c2], Tvec[c2]
                );
                pt3d.z += cfg.z_offset;
                live[mi]       = pt3d;
                last_known[mi] = pt3d;
            } catch (const std::exception& e) {
                std::cerr << "Triangulation failed for marker " << mid << ": " << e.what() << std::endl;
                live[mi] = std::nullopt;
                lost_ids.push_back(mid);
            } catch (...) {
                std::cerr << "Triangulation failed for marker " << mid << ": unknown error" << std::endl;
                live[mi] = std::nullopt;
                lost_ids.push_back(mid);
            }
        }

        // -- Draw 2D overlays --
        std::vector<cv::Mat> display;
        for (int ci = 0; ci < n_cams; ++ci) {
            cv::Mat vis = frames[ci].image.clone();
            int cam_id = cfg.cameras[ci];

            for (int mi = 0; mi < NUM_MARKERS; ++mi) {
                int mid = MARKER_IDS[mi];
                if (!detections[ci].count(mid)) continue;
                auto pt = detections[ci][mid];
                cv::Point2i ip{static_cast<int>(pt.x), static_cast<int>(pt.y)};
                cv::circle(vis, ip, 8,  MARKER_COLORS[mi], -1);
                cv::circle(vis, ip, 11, cv::Scalar(255,255,255), 1);
                cv::putText(vis, MARKER_NAMES[mi],
                            {ip.x + 13, ip.y + 5},
                            cv::FONT_HERSHEY_SIMPLEX, 0.45, MARKER_COLORS[mi], 1);
            }

            // Lost-marker banner
            if (!lost_ids.empty()) {
                std::string msg = "LOST:";
                for (int lid : lost_ids) {
                    for (int mi = 0; mi < NUM_MARKERS; ++mi)
                        if (MARKER_IDS[mi] == lid) { msg += " "; msg += MARKER_NAMES[mi]; }
                }
                cv::rectangle(vis, {0,0}, {vis.cols, 30}, cv::Scalar(30, 30, 180), -1);
                cv::putText(vis, msg, {8, 21},
                            cv::FONT_HERSHEY_SIMPLEX, 0.6, cv::Scalar(255,255,255), 2);
            }

            cv::putText(vis, "Cam " + std::to_string(cam_id),
                        {vis.cols - 90, vis.rows - 10},
                        cv::FONT_HERSHEY_SIMPLEX, 0.5, cv::Scalar(160,160,160), 1);
            display.push_back(vis);
        }

        // Stack + scale
        cv::Mat combined;
        cv::vconcat(display, combined);
        const int max_h = 900;
        if (combined.rows > max_h) {
            float s = static_cast<float>(max_h) / combined.rows;
            cv::resize(combined, combined, {}, s, s);
        }
        cv::imshow("ArUco Pose 3D - Cameras", combined);

        // -- 3D view --
        if (show_3d) {
            cv::Mat img3d = render3D(live, last_known, view3d);
            cv::imshow("ArUco Pose 3D - 3D View", img3d);
        }

        // Console status
        int n_vis = NUM_MARKERS - static_cast<int>(lost_ids.size());
        if (!lost_ids.empty()) {
            std::cout << "\r[" << n_vis << "/4 visible] LOST:";
            for (int lid : lost_ids) {
                for (int mi = 0; mi < NUM_MARKERS; ++mi)
                    if (MARKER_IDS[mi] == lid) std::cout << " " << MARKER_NAMES[mi];
            }
            std::cout << "          " << std::flush;
        } else {
            std::cout << "\r[4/4 visible] All markers tracked        " << std::flush;
        }

        // Keyboard
        int key = cv::waitKey(1) & 0xFF;
        if (key == 'q')        break;
        else if (key == '3')   { show_3d = !show_3d; if (!show_3d) cv::destroyWindow("ArUco Pose 3D - 3D View"); }
        else if (key == 'a')   view3d.azim_deg = std::fmod(view3d.azim_deg - 5.0f + 360.0f, 360.0f);
        else if (key == 'd')   view3d.azim_deg = std::fmod(view3d.azim_deg + 5.0f, 360.0f);
        else if (key == 'w')   view3d.elev_deg = std::min(view3d.elev_deg + 5.0f,  90.0f);
        else if (key == 'z')   view3d.elev_deg = std::max(view3d.elev_deg - 5.0f, -90.0f);
    }

    std::cout << "\n";
    multicam.close();
    cv::destroyAllWindows();
    return 0;
}
