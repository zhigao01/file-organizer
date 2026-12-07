import { extensionOf } from "@/lib/organizer";

export type WorkFile = {
  id: string;
  name: string;
  path: string;
  ext: string;
  size: number;
  mtime: number;
  getBytes: () => Promise<Uint8Array>;
  getSample: () => Promise<Uint8Array>;
  getPreview: () => Promise<Uint8Array>;
};

const encoder = new TextEncoder();

function at(year: number, month: number, day: number): number {
  return Date.UTC(year, month - 1, day, 2, 30, 0);
}

function make(path: string, body: string, mtime: number): WorkFile {
  const bytes = encoder.encode(body);
  const name = path.split("/").pop() ?? path;
  return {
    id: path,
    name,
    path,
    ext: extensionOf(name),
    size: bytes.byteLength,
    mtime,
    getBytes: async () => bytes,
    getSample: async () => bytes,
    getPreview: async () => bytes.subarray(0, 1600),
  };
}

const THREE_BODY = "三体·电子书正文\n叶文洁在红岸基地按下了发射键。\n";
const NOTES = "读书笔记\n- 保留 epub\n- 其余格式可归档\n";

/** A small Chinese library that exercises every grouping rule. */
export function createDemoLibrary(): WorkFile[] {
  return [
    make("小说/三体.epub", THREE_BODY, at(2024, 3, 2)),
    make("小说/三体.mobi", "三体 mobi 精简版\n", at(2024, 3, 2)),
    make("小说/三体.txt", "三体 纯文本\n", at(2023, 11, 18)),
    make("小说/三体 - 副本.epub", THREE_BODY, at(2025, 1, 9)),
    make("小说/活着.azw3", "活着 azw3\n福贵的故事，这一版更完整。\n", at(2022, 8, 1)),
    make("小说/活着.pdf", "活着 pdf 扫描说明\n", at(2022, 8, 2)),
    make("小说/活着.txt", "活着 txt\n", at(2021, 5, 4)),
    make("小说/百年孤独.epub", "百年孤独\n多年以后，奥雷里亚诺上校将会回想起。\n", at(2020, 1, 12)),
    make("资料/红楼梦.epub", "红楼梦 epub\n", at(2019, 4, 20)),
    make("资料/红楼梦.azw3", "红楼梦 azw3\n", at(2019, 4, 21)),
    make("资料/红楼梦.pdf", "红楼梦 pdf\n", at(2018, 12, 1)),
    make("资料/笔记.txt", NOTES, at(2025, 6, 6)),
    make("资料/笔记 (1).txt", NOTES, at(2025, 6, 7)),
    make("下载/备忘.txt", "购物备忘：宣纸、墨、线装线。\n", at(2024, 9, 9)),
    make("归档/备忘.txt", "另一处的同名备忘，内容不同。\n", at(2024, 9, 10)),
    make("下载/人类简史.epub", "人类简史 epub\n", at(2023, 2, 14)),
    make("下载/人类简史.mobi", "人类简史 mobi\n", at(2023, 2, 14)),
    make("下载/明朝那些事儿.epub", "明朝那些事儿 epub\n", at(2021, 7, 7)),
    make("下载/明朝那些事儿.txt", "明朝那些事儿 txt\n", at(2021, 7, 8)),
    make("下载/封面.jpg", "not-a-real-jpeg-but-a-distinct-file", at(2024, 12, 12)),
    make("下载/报告.txt", "季度报告正文\n", at(2024, 2, 2)),
    make("下载/报告 - 副本.txt", "季度报告的复制件\n", at(2024, 2, 3)),
    make("下载/报告 (1).txt", "季度报告又一份\n", at(2024, 2, 4)),
    make("资料/空白.txt", "", at(2024, 1, 2)),
    make("下载/朗诵.mp3", "朗诵音频占位\n", at(2024, 4, 4)),
    make("归档/书库.zip", "zip-placeholder", at(2024, 5, 5)),
    make("代码/整理.py", "print('整理')\n", at(2025, 2, 2)),
    make("资料/书单.xlsx", "xlsx-placeholder", at(2023, 8, 8)),
    make("资料/阅读笔记.note", "还没有归类的扩展名\n", at(2024, 6, 6)),
    make("下载/空白.txt", "", at(2024, 6, 1)),
    make("下载/Thumbs.db", "系统缩略图缓存", at(2024, 6, 2)),
    make("说明", "这个文件没有扩展名。\n", at(2024, 1, 1)),
  ];
}

