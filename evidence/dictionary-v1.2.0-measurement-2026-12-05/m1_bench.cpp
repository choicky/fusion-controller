#include <chrono>
#include <fstream>
#include <iostream>
#include <memory>
#include <sstream>
#include <string>
#include <vector>

#include "libime/core/userlanguagemodel.h"
#include "libime/pinyin/pinyincontext.h"
#include "libime/pinyin/pinyindictionary.h"
#include "libime/pinyin/pinyinime.h"

namespace {

long readProcStatusKb(const std::string &key) {
    std::ifstream in("/proc/self/status");
    std::string line;
    while (std::getline(in, line)) {
        if (line.rfind(key, 0) == 0) {
            std::istringstream iss(line.substr(key.size()));
            long val = 0;
            iss >> val;
            return val;
        }
    }
    return -1;
}

} // namespace

int main(int argc, char **argv) {
    if (argc < 4) {
        std::cerr << "Usage:\n"
                  << "  m1_bench --bench-load <lm> <base_dict> [extra_dict ...]\n"
                  << "  m1_bench --eval <lm> <base_dict> <inputs.tsv> <out.tsv> [extra_dict ...]\n";
        return 2;
    }

    const std::string mode = argv[1];
    const std::string lmPath = argv[2];
    const std::string baseDictPath = argv[3];

    if (mode == "--bench-load") {
        std::vector<std::string> extraDicts;
        for (int i = 4; i < argc; ++i) {
            extraDicts.emplace_back(argv[i]);
        }

        const long rssBeforeKb = readProcStatusKb("VmRSS:");
        const auto t0 = std::chrono::steady_clock::now();

        auto model = std::make_unique<libime::UserLanguageModel>(lmPath.c_str());
        auto dict = std::make_unique<libime::PinyinDictionary>();
        dict->load(libime::PinyinDictionary::SystemDict, baseDictPath.c_str(),
                   libime::PinyinDictFormat::Binary);
        const auto tBase = std::chrono::steady_clock::now();

        for (size_t i = 0; i < extraDicts.size(); ++i) {
            dict->addEmptyDict();
            dict->load(libime::PinyinDictionary::UserDict + 1 + i,
                       extraDicts[i].c_str(),
                       libime::PinyinDictFormat::Binary);
        }
        libime::PinyinIME ime(std::move(dict), std::move(model));
        ime.setNBest(2);
        ime.setScoreFilter(1);

        const auto tEnd = std::chrono::steady_clock::now();
        const long rssAfterKb = readProcStatusKb("VmRSS:");
        const long hwmAfterKb = readProcStatusKb("VmHWM:");

        const double baseMs =
            std::chrono::duration<double, std::milli>(tBase - t0).count();
        const double extraMs =
            std::chrono::duration<double, std::milli>(tEnd - tBase).count();
        const double totalMs =
            std::chrono::duration<double, std::milli>(tEnd - t0).count();

        std::cout << "base_ms=" << baseMs << " extra_ms=" << extraMs
                  << " total_ms=" << totalMs << " rss_before_kb=" << rssBeforeKb
                  << " rss_after_kb=" << rssAfterKb
                  << " hwm_after_kb=" << hwmAfterKb << '\n';
        return 0;
    }

    if (mode == "--eval") {
        if (argc < 6) {
            std::cerr << "--eval requires <lm> <base_dict> <inputs.tsv> <out.tsv> [extra_dict ...]\n";
            return 2;
        }
        const std::string inputsPath = argv[4];
        const std::string outPath = argv[5];
        std::vector<std::string> extraDicts;
        for (int i = 6; i < argc; ++i) {
            extraDicts.emplace_back(argv[i]);
        }

        auto model = std::make_unique<libime::UserLanguageModel>(lmPath.c_str());
        auto dict = std::make_unique<libime::PinyinDictionary>();
        dict->load(libime::PinyinDictionary::SystemDict, baseDictPath.c_str(),
                   libime::PinyinDictFormat::Binary);
        for (size_t i = 0; i < extraDicts.size(); ++i) {
            dict->addEmptyDict();
            dict->load(libime::PinyinDictionary::UserDict + 1 + i,
                       extraDicts[i].c_str(),
                       libime::PinyinDictFormat::Binary);
        }

        libime::PinyinIME ime(std::move(dict), std::move(model));
        ime.setNBest(2);
        ime.setScoreFilter(1);
        libime::PinyinContext ctx(&ime);

        std::ifstream in(inputsPath);
        std::ofstream out(outPath);
        std::string line;
        while (std::getline(in, line)) {
            if (line.empty() || line[0] == '#') {
                continue;
            }
            std::istringstream iss(line);
            std::string id, category, pinyin, expected;
            if (!std::getline(iss, id, '\t') ||
                !std::getline(iss, category, '\t') ||
                !std::getline(iss, pinyin, '\t')) {
                continue;
            }
            std::getline(iss, expected, '\t');

            ctx.clear();
            ctx.type(pinyin);
            const auto &cands = ctx.candidates();
            out << id << '\t' << category << '\t' << pinyin << '\t' << expected;
            for (size_t k = 0; k < 5; ++k) {
                out << '\t' << (k < cands.size() ? cands[k].toString() : "");
            }
            out << '\n';
        }
        return 0;
    }

    std::cerr << "Unknown mode: " << mode << '\n';
    return 2;
}
