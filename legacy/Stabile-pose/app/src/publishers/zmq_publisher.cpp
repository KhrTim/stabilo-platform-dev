#include "publishers/zmq_publisher.hpp"
#include <nlohmann/json.hpp>
#include <sstream>

namespace pose3d {

using json = nlohmann::json;

ZmqPublisher::ZmqPublisher(const std::string& endpoint)
    : context_(1), socket_(context_, zmq::socket_type::pub) {
    socket_.bind(endpoint);
}

std::string ZmqPublisher::formatMessage(const PublishData& data) {
    json j;
    j["timestamp_ms"] = data.timestamp_ms;
    j["frame_id"] = data.frame_id;

    j["skeletons"] = json::array();
    for (const auto& skeleton : data.skeletons) {
        json skel;
        skel["id"] = skeleton.id;

        skel["keypoints"] = json::array();
        for (int i = 0; i < NUM_KEYPOINTS; ++i) {
            json kp;
            kp["name"] = COCO_KEYPOINT_NAMES[i];
            kp["x"] = skeleton.keypoints_3d[i].x;
            kp["y"] = skeleton.keypoints_3d[i].y;
            kp["z"] = skeleton.keypoints_3d[i].z;
            kp["confidence"] = skeleton.keypoints_conf[i];
            skel["keypoints"].push_back(kp);
        }

        j["skeletons"].push_back(skel);
    }

    j["cameras"] = json::array();
    for (const auto& [id, pos] : data.camera_positions) {
        json cam;
        cam["id"] = id;
        cam["x"] = pos.x;
        cam["y"] = pos.y;
        cam["z"] = pos.z;
        j["cameras"].push_back(cam);
    }

    return j.dump();
}

void ZmqPublisher::publish(const PublishData& data) {
    std::string topic = "skeleton";
    std::string message = formatMessage(data);

    socket_.send(zmq::buffer(topic), zmq::send_flags::sndmore);
    socket_.send(zmq::buffer(message), zmq::send_flags::none);
}

}  // namespace pose3d
