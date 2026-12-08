#include <algorithm>
#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

using Clock = std::chrono::steady_clock;

struct Patient {
    int id;
    std::string name;
    int age;
    std::string jsonRecord{}; // Serialized SQLite record for the dashboard
};

class AVL {
    struct Node {
        const Patient* patient;
        Node* left = nullptr;
        Node* right = nullptr;
        int height = 1;
    };
    Node* root = nullptr;
    std::size_t count = 0;
    static int height(Node* node) { return node ? node->height : 0; }
    static void update(Node* node) {
        node->height = 1 + std::max(height(node->left), height(node->right));
    }
    Node* rotate(Node* node, bool right) {
        Node* pivot = right ? node->left : node->right;
        if (right) {
            node->left = pivot->right;
            pivot->right = node;
        } else {
            node->right = pivot->left;
            pivot->left = node;
        }
        update(node);
        update(pivot);
        ++rotations;
        return pivot;
    }
    Node* balance(Node* node) {
        update(node);
        int difference = height(node->left) - height(node->right);
        if (difference > 1) {
            if (height(node->left->right) > height(node->left->left))
                node->left = rotate(node->left, false);
            return rotate(node, true);
        }
        if (difference < -1) {
            if (height(node->right->left) > height(node->right->right))
                node->right = rotate(node->right, true);
            return rotate(node, false);
        }
        return node;
    }
    Node* insert(Node* node, const Patient& patient) {
        if (!node) {
            ++count;
            return new Node{&patient};
        }
        if (patient.id < node->patient->id) node->left = insert(node->left, patient);
        else if (patient.id > node->patient->id) node->right = insert(node->right, patient);
        else node->patient = &patient;
        return balance(node);
    }
    Node* erase(Node* node, int id) {
        if (!node) return nullptr;
        if (id < node->patient->id) node->left = erase(node->left, id);
        else if (id > node->patient->id) node->right = erase(node->right, id);
        else {
            if (!node->left || !node->right) {
                Node* child = node->left ? node->left : node->right;
                delete node;
                --count;
                return child;
            }
            Node* next = node->right;
            while (next->left) next = next->left;
            node->patient = next->patient;
            node->right = erase(node->right, next->patient->id);
        }
        return balance(node);
    }
    static void clear(Node* node) {
        if (!node) return;
        clear(node->left);
        clear(node->right);
        delete node;
    }
public:
    AVL() = default;
    AVL(const AVL&) = delete;
    AVL& operator=(const AVL&) = delete;
    ~AVL() { clear(root); }
    std::size_t rotations = 0;
    void insert(const Patient& patient) { root = insert(root, patient); }
    void erase(int id) { root = erase(root, id); }
    int height() const { return height(root); }
    std::size_t bytes() const { return sizeof(*this) + count * sizeof(Node); }
    const Patient* find(int id) const {
        Node* node = root;
        while (node) {
            if (id == node->patient->id) return node->patient;
            node = id < node->patient->id ? node->left : node->right;
        }
        return nullptr;
    }
};

class HashTable {
    struct Entry {
        const Patient* patient;
        Entry* next;
    };
    std::vector<Entry*> buckets;
    std::size_t count = 0;
    double threshold;
    static std::size_t index(int id, std::size_t size) {
        // Mix sequential synthetic IDs before assigning a bucket.
        std::uint32_t value = static_cast<std::uint32_t>(id);
        value = (value ^ (value >> 16)) * 0x7feb352du;
        value = (value ^ (value >> 15)) * 0x846ca68bu;
        return (value ^ (value >> 16)) % size;
    }
    void grow() {
        auto start = Clock::now();
        std::vector<Entry*> expanded(buckets.size() * 2);
        for (Entry* entry : buckets) {
            while (entry) {
                Entry* next = entry->next;
                auto slot = index(entry->patient->id, expanded.size());
                entry->next = expanded[slot];
                expanded[slot] = entry;
                entry = next;
            }
        }
        buckets.swap(expanded);
        ++resizes;
        resizeMs += std::chrono::duration<double, std::milli>(Clock::now() - start).count();
    }
public:
    explicit HashTable(double maxLoad) : buckets(16), threshold(maxLoad) {}
    HashTable(const HashTable&) = delete;
    HashTable& operator=(const HashTable&) = delete;
    ~HashTable() {
        for (Entry* entry : buckets) {
            while (entry) {
                Entry* next = entry->next;
                delete entry;
                entry = next;
            }
        }
    }
    std::size_t collisions = 0;
    std::size_t resizes = 0;
    double resizeMs = 0;
    double load() const { return static_cast<double>(count) / buckets.size(); }
    std::size_t bytes() const {
        return sizeof(*this) + buckets.capacity() * sizeof(Entry*) + count * sizeof(Entry);
    }
    void insert(const Patient& patient) {
        auto slot = index(patient.id, buckets.size());
        for (Entry* entry = buckets[slot]; entry; entry = entry->next) {
            if (entry->patient->id == patient.id) {
                entry->patient = &patient;
                return;
            }
        }
        if (count + 1 > buckets.size() * threshold) {
            grow();
            slot = index(patient.id, buckets.size());
        }
        bool collision = buckets[slot] != nullptr;
        buckets[slot] = new Entry{&patient, buckets[slot]};
        collisions += collision;
        ++count;
    }
    const Patient* find(int id) const {
        for (Entry* entry = buckets[index(id, buckets.size())]; entry; entry = entry->next)
            if (entry->patient->id == id) return entry->patient;
        return nullptr;
    }
};

std::vector<Patient> dataset(int count) {
    std::vector<Patient> patients;
    patients.reserve(count);
    for (int id = 1; id <= count; ++id)
        patients.push_back({id, "Synthetic Patient " + std::to_string(id), 18 + id % 73});
    return patients;
}

int verify(const Patient* result, const std::vector<Patient>& patients, int id) {
    const Patient* expected = id >= 1 && id <= static_cast<int>(patients.size())
        ? &patients[id - 1] : nullptr;
    if (result != expected) throw std::runtime_error("Incorrect lookup for ID " + std::to_string(id));
    return result ? result->id : 0;
}

struct Metrics {
    double insertMs;
    double lookupNs;
};

template<class Index>
Metrics measure(Index& index, const std::vector<Patient>& patients,
                const std::vector<int>& order, const std::vector<int>& queries) {
    auto start = Clock::now();
    for (int id : order) index.insert(patients[id - 1]);
    double insertMs = std::chrono::duration<double, std::milli>(Clock::now() - start).count();
    for (const auto& patient : patients) verify(index.find(patient.id), patients, patient.id);
    verify(index.find(0), patients, 0);
    std::uint64_t expected = 0;
    for (int id : queries) expected += verify(index.find(id), patients, id);

    std::vector<double> timings;
    for (int trial = 0; trial < 5; ++trial) {
        std::uint64_t sum = 0;
        start = Clock::now();
        for (int id : queries) {
            const Patient* patient = index.find(id);
            sum += patient ? patient->id : 0;
        }
        double elapsed = std::chrono::duration<double, std::nano>(Clock::now() - start).count();
        if (sum != expected) throw std::runtime_error("Lookup checksum mismatch");
        timings.push_back(elapsed / queries.size());
    }
    std::sort(timings.begin(), timings.end());
    return {insertMs, timings[timings.size() / 2]};
}

void benchmark(bool quick) {
    std::filesystem::create_directories("results");
    std::ofstream report("results/benchmark.csv");
    report.exceptions(std::ios::badbit | std::ios::failbit);
    report << "records,max_hash_load,final_hash_load,avl_build_ms,hash_build_ms,"
              "avl_lookup_ns,hash_lookup_ns,avl_bytes,hash_bytes,avl_height,avl_rotations,"
              "hash_collisions,hash_resizes,hash_resize_ms\n" << std::fixed << std::setprecision(4);
    for (int size : {10000, 50000, 100000, 250000, 500000}) {
        auto patients = dataset(size);
        std::mt19937 random(2026);
        std::vector<int> order(size);
        std::iota(order.begin(), order.end(), 1);
        std::shuffle(order.begin(), order.end(), random);
        std::vector<int> queries;
        std::uniform_int_distribution<int> existing(1, size);
        for (int query = 0; query < 100000; ++query)
            queries.push_back(query % 2 ? existing(random) : size + query + 1);
        for (double threshold : {0.50, 0.75, 1.50}) {
            AVL avl;
            HashTable hash(threshold);
            auto avlTimes = measure(avl, patients, order, queries);
            auto hashTimes = measure(hash, patients, order, queries);
            report << size << ',' << threshold << ',' << hash.load() << ','
                   << avlTimes.insertMs << ',' << hashTimes.insertMs << ','
                   << avlTimes.lookupNs << ',' << hashTimes.lookupNs << ','
                   << avl.bytes() << ',' << hash.bytes() << ',' << avl.height() << ','
                   << avl.rotations << ',' << hash.collisions << ',' << hash.resizes << ','
                   << hash.resizeMs << '\n';
            std::cout << size << " records, threshold " << threshold << ": AVL "
                      << avlTimes.lookupNs << " ns, Hash " << hashTimes.lookupNs << " ns\n";
        }
        if (quick) break;
    }
    report.close();
    std::cout << "Saved results/benchmark.csv\n";
}

void demo() {
    auto patients = dataset(10000);
    AVL avl;
    HashTable hash(0.75);
    for (const auto& patient : patients) {
        avl.insert(patient);
        hash.insert(patient);
    }
    std::cout << "Enter a synthetic patient ID (1–10000; 0 exits).\n";
    std::string input;
    while (std::cout << "ID: " && std::getline(std::cin, input)) {
        int id;
        try {
            std::size_t end;
            id = std::stoi(input, &end);
            if (end != input.size() || id < 0) throw std::invalid_argument("ID");
        } catch (const std::logic_error&) {
            std::cout << "Enter one non-negative integer, e.g. 1025.\n";
            continue;
        }
        if (!id) return;
        const char* labels[] = {"AVL Tree", "Hash Table"};
        int method = 0;
        for (auto result : {avl.find(id), hash.find(id)}) {
            std::cout << labels[method++] << ": " << (result ? result->name + ", age " + std::to_string(result->age)
                                 : "Record not found") << '\n';
        }
    }
}

void selfTest() {
    const auto patients = dataset(1000);
    for (bool reverse : {false, true}) {
        AVL avl;
        for (int i = 0; i < 1000; ++i) avl.insert(patients[reverse ? 999 - i : i]);
        if (avl.height() > 15 || avl.rotations == 0) throw std::runtime_error("AVL balance failed");
        for (int id = 1; id <= 1000; ++id) verify(avl.find(id), patients, id);
        for (int id = 2; id <= 1000; id += 2) avl.erase(id);
        avl.erase(2000);
        for (int id = 1; id <= 1000; ++id) {
            if (id % 2) verify(avl.find(id), patients, id);
            else if (avl.find(id)) throw std::runtime_error("AVL deletion failed");
        }
        for (int id = 1; id <= 1000; id += 2) avl.erase(id);
        if (avl.height() != 0) throw std::runtime_error("AVL should be empty");
    }
    HashTable hash(0.75);
    for (const auto& patient : patients) hash.insert(patient);
    if (!hash.resizes || !hash.collisions) throw std::runtime_error("Hash growth/collision test failed");
    for (int id = 1; id <= 1000; ++id) verify(hash.find(id), patients, id);
    verify(hash.find(1001), patients, 1001);
    Patient replacement{42, "Updated synthetic record", 30};
    hash.insert(replacement);
    if (hash.find(42) != &replacement) throw std::runtime_error("Hash update failed");
    std::cout << "Self-test passed\n";
}

// Line-based bridge to the local HTTP server. Generated names contain only letters,
// spaces and digits, so they can be included directly in JSON strings.
void writePatient(const Patient& patient) {
    if (!patient.jsonRecord.empty()) {
        std::cout << patient.jsonRecord;
        return;
    }
    std::cout << "{\"id\":" << patient.id << ",\"name\":\"" << patient.name
              << "\",\"age\":" << patient.age << '}';
}

void serveDataset() {
    // Python sends one line per database record, followed by normal search commands.
    std::string commandHeader;
    int count;
    if (!(std::cin >> commandHeader >> count) || commandHeader != "load" || count != 1000)
        throw std::runtime_error("Expected 1,000 SQLite patient records");
    std::string line;
    std::getline(std::cin, line);
    std::vector<Patient> patients;
    patients.reserve(count);
    for (int expected = 1; expected <= count; ++expected) {
        int id;
        if (!(std::cin >> id) || id != expected || !std::getline(std::cin, line))
            throw std::runtime_error("Invalid or missing patient ID");
        const auto first = line.find_first_not_of(' ');
        if (first == std::string::npos || line[first] != '{')
            throw std::runtime_error("Invalid patient payload");
        patients.push_back({id, "", 0, line.substr(first)});
    }
    AVL avl;
    HashTable hash(0.75);
    for (const auto& patient : patients) {
        avl.insert(patient);
        hash.insert(patient);
    }
    std::string command;
    while (std::cin >> command) {
        if (command == "stats") {
            std::cout << "{\"total\":" << patients.size() << ",\"height\":" << avl.height()
                      << ",\"rotations\":" << avl.rotations << ",\"collisions\":"
                      << hash.collisions << ",\"load\":" << hash.load() << '}';
        } else if (command == "page") {
            std::size_t offset, limit;
            if (!(std::cin >> offset >> limit)) return;
            std::cout << "{\"total\":" << patients.size() << ",\"records\":[";
            if (offset < patients.size()) {
                limit = std::min(limit, patients.size() - offset);
                for (std::size_t i = 0; i < limit; ++i) {
                    if (i) std::cout << ',';
                    writePatient(patients[offset + i]);
                }
            }
            std::cout << "]}";
        } else if (command == "find") {
            int id;
            if (!(std::cin >> id)) return;
            auto start = Clock::now();
            const Patient* fromAvl = avl.find(id);
            auto middle = Clock::now();
            const Patient* fromHash = hash.find(id);
            auto end = Clock::now();
            if (fromAvl != fromHash) throw std::runtime_error("Index results disagree");
            std::cout << "{\"avl_ns\":"
                      << std::chrono::duration_cast<std::chrono::nanoseconds>(middle - start).count()
                      << ",\"hash_ns\":"
                      << std::chrono::duration_cast<std::chrono::nanoseconds>(end - middle).count()
                      << ",\"record\":";
            if (fromAvl) writePatient(*fromAvl);
            else std::cout << "null";
            std::cout << '}';
        } else {
            std::cout << "{\"error\":\"Unknown command\"}";
        }
        std::cout << std::endl;
    }
}

int main(int argc, char** argv) {
    try {
        const std::string command = argc == 2 ? argv[1] : "";
        if (command == "demo") demo();
        else if (command == "quick" || command == "benchmark") benchmark(command == "quick");
        else if (command == "serve") serveDataset();
        else if (command == "test") selfTest();
        else {
            std::cerr << "Usage: ./ayush {demo|quick|benchmark|test|serve}\n";
            return 1;
        }
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
