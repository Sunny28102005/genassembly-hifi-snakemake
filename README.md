# Quy trình lắp ráp và chú giải hệ gen Cyrto

Quy trình Snakemake phục vụ lắp ráp và chú giải hệ gen loài *Cyrtodactylus gialaiensis* từ dữ liệu đọc dài PacBio HiFi. Quy trình kết hợp lắp ráp hệ gen, nhận diện trình tự lặp, dự đoán cấu trúc gene và chú giải chức năng protein trên hạ tầng tính toán hiệu năng cao (HPC).

> **Trạng thái phát triển:** Đây là quy trình nghiên cứu đang được chuẩn bị để công bố, chưa phải gói có thể triển khai trực tiếp trên mọi hệ thống. Đồ thị công việc đã được kiểm tra bằng chế độ dry-run với Snakemake 9.26.1 trên HPC ban đầu; bản workflow đã điều chỉnh chưa được kiểm thử độc lập từ dữ liệu thô đến toàn bộ đầu ra cuối cùng. Một số rule, đường dẫn, cơ sở dữ liệu và thiết lập cụm máy vẫn phụ thuộc hệ thống đã sử dụng. Xem mục [Khả năng triển khai và các giới hạn](#khả-năng-triển-khai-và-các-giới-hạn) trước khi chạy.

## Tổng quan quy trình

1. Kiểm tra đặc điểm các đoạn đọc HiFi bằng NanoPlot và lắp ráp contig bằng Hifiasm.
2. Giảm các trình tự dư thừa có khả năng liên quan đến haplotype bằng purge_dups; đánh giá bản lắp ráp bằng QUAST và BUSCO.
3. Phân loại thư viện consensus trình tự lặp bằng RepeatClassifier và che mềm hệ gen bằng RepeatMasker. Cấu hình hiện tại sử dụng thư viện consensus được phục hồi từ lần chạy RepeatModeler trước đó.
4. Dự đoán gene mã hóa protein bằng GALBA với protein tham chiếu làm bằng chứng hỗ trợ. Trích xuất protein bằng gffread và chọn protein đại diện dài nhất cho mỗi gene.
5. Đánh giá tập protein bằng BUSCO; chú giải bằng eggNOG-mapper, DIAMOND đối chiếu Swiss-Prot và InterProScan 6.
6. Tạo GFF3 đại diện có thông tin chú giải eggNOG, trích xuất trình tự CDS đại diện và kiểm tra sự tương ứng giữa CDS và protein.

`workflow/Snakefile.full_repeat` gọi `Snakefile.repeat`; tệp này tiếp tục gọi `Snakefile`. Mục tiêu của nhánh đầy đủ không yêu cầu GenomeScope, POLCA, WindowMasker hoặc GeMoMa. Một số rule thử nghiệm và rule cho nhánh phân tích khác vẫn còn trong `workflow/Snakefile`; sự hiện diện của chúng không có nghĩa chúng thuộc nhánh RepeatMasker mặc định.

## Cấu trúc thư mục

```text
config/
  config.yaml                 Dữ liệu đầu vào và đường dẫn công cụ, cơ sở dữ liệu
  repeat.yaml                 Thư viện repeat, FamDB và môi trường thực thi
workflow/
  Snakefile                   Rule lắp ráp và các rule cũ
  Snakefile.repeat            Rule thư viện repeat và RepeatMasker
  Snakefile.full_repeat       Quy trình chính sử dụng RepeatMasker
  scripts/
    normalize_proteins_full.py
    wrap_fasta_full.py
    nanoplot_progress.py      Script hỗ trợ được giữ từ các lần kiểm thử trước
README.md
```

Điểm vào của nhánh đầy đủ khai báo `results/full_repeat.complete` là mục tiêu cuối. Các thư mục `results/` và `.snakemake/` được tạo trong quá trình làm việc, dùng để lưu đầu ra và thông tin thực thi. Tùy bản sao, thư mục `workflow/` có thể chứa thêm các Snakefile hoặc script thử nghiệm.

## Yêu cầu phần mềm và dữ liệu

Quy trình được phát triển trên Linux, sử dụng SLURM và Snakemake **9.26.1**. Hệ thống cần có plugin SLURM executor của Snakemake, Bash, Conda và Python. GALBA chạy từ container SIF thông qua lệnh `singularity`; InterProScan 6 sử dụng Nextflow, Apptainer và SLURM để điều phối các tác vụ nội bộ. Khả năng chạy container và gửi job con phụ thuộc cấu hình của từng hệ thống HPC.

Các công cụ liên quan gồm NanoPlot, Hifiasm, minimap2, purge_dups, QUAST, BUSCO, RepeatModeler, RepeatClassifier, RepeatMasker, gffread, GALBA, DIAMOND, eggNOG-mapper và InterProScan 6. Workflow hiện gọi các môi trường Conda có tên như `p3.11`, `genome-assembly`, `assembly`, `quast_env`, `busco_env`, `repeatmodeler2`, `eggnog_env` và `diamond`. Hiện chưa có bộ tệp mô tả môi trường để tái lập cài đặt; người sử dụng cần tự chuẩn bị và kiểm tra các công cụ cùng thư viện phụ thuộc.

Dữ liệu cần chuẩn bị gồm reads PacBio HiFi định dạng FASTQ, protein tham chiếu cho GALBA, cấu hình AUGUSTUS mẫu, bộ dữ liệu dòng tiến hóa BUSCO, FamDB tương thích, cơ sở dữ liệu eggNOG, cơ sở dữ liệu Swiss-Prot ở định dạng DIAMOND, cùng dữ liệu tham chiếu và container của InterProScan 6. Phân tích ban đầu sử dụng BUSCO `sauropsida_odb12.2` và dữ liệu InterPro 110.0; tên đầu ra và lệnh hiện tại đang phụ thuộc các phiên bản này. Cần tải dữ liệu và container từ nhà cung cấp tương ứng, đồng thời kiểm tra điều kiện sử dụng và tính tương thích.

Workflow còn tham chiếu tới ba script **nằm ngoài gói mã nguồn này**: script chọn protein dài nhất, script tạo GFF đại diện và script kiểm tra CDS–protein. Các đường dẫn tương ứng được khai báo bằng `selector`, `gff_builder` và `cds_checker` trong `config/config.yaml`. Cần cung cấp các script tương thích hoặc đưa chúng vào repository trước khi phân phối.

## Cấu hình

Chỉnh sửa `config/config.yaml` và `config/repeat.yaml` theo hệ thống sử dụng. Các khóa quan trọng gồm:

| Khóa | Vai trò |
| --- | --- |
| `sample`, `hifi` | Tên mẫu và đường dẫn FASTQ HiFi |
| `conda_base` | Thư mục Conda gốc chứa `etc/profile.d/conda.sh` |
| `busco_lineage` | Thư mục dữ liệu dòng tiến hóa BUSCO |
| `reference_protein` | Protein tham chiếu sử dụng cho GALBA |
| `galba_sif`, `augustus_config_template` | Container GALBA và cấu hình AUGUSTUS mẫu |
| `eggnog_data` | Cơ sở dữ liệu eggNOG-mapper |
| `selector`, `gff_builder`, `cds_checker` | Ba script hỗ trợ hiện ở ngoài repository |
| `repeat_famdb` | Cài đặt FamDB sử dụng cho RepeatClassifier |
| `repeat_existing_consensi` | File consensus có sẵn; nếu có giá trị, workflow chọn nhánh phục hồi |
| `repeatmodeler_env`, `repeatmasker_env` | Môi trường Conda cho phân tích repeat |
| `repeatmasker_parallel_jobs` | Giá trị `-pa` của RepeatMasker |

**Chỉ sửa YAML chưa đủ để chạy trên hệ thống khác.** Các Snakefile vẫn chứa trực tiếp một số đường dẫn tải BUSCO, Swiss-Prot, Nextflow, dữ liệu và cache InterProScan, đường dẫn gắn container và tên đầu ra cụ thể. Tên partition và account SLURM được khai báo trong tài nguyên của các rule; cấu hình Nextflow của InterProScan cũng có thiết lập cluster riêng. Các thông tin này cần được rà soát và chuyển thành tham số khi triển khai trên hệ thống khác.

Trong lần phân tích gốc, `repeat_existing_consensi` trỏ đến thư viện được phục hồi từ lần chạy RepeatModeler trước. Khi khóa này có giá trị, DAG đang hoạt động sao chép thư viện và chạy RepeatClassifier; nó không chạy lại RepeatModeler. Để trống khóa sẽ chọn rule RepeatModeler, nhưng nhánh này **chưa được kiểm thử hoàn chỉnh từ đầu đến cuối**: lần chạy trước đã tìm được các họ consensus rồi gặp lỗi FamDB ở bước phân loại nội bộ. Cần kiểm thử thiết lập RepeatModeler/FamDB trước khi dựa vào nhánh tìm kiếm mới.

## Kiểm tra quy trình bằng dry-run

Sau khi chuẩn bị các phụ thuộc và chỉnh cấu hình, chạy tại thư mục gốc của dự án:

```bash
snakemake -s workflow/Snakefile.full_repeat \
  --executor slurm \
  --jobs 2 \
  --cores 36 \
  --latency-wait 60 \
  -n -p -- results/full_repeat.complete
```

Dry-run hiển thị kế hoạch tác vụ; nó không thực thi và cũng không xác nhận mọi chương trình, cơ sở dữ liệu hoặc container đều hoạt động. Cần kiểm tra DAG, tài nguyên yêu cầu và lý do các bước được lên lịch lại trước khi gửi job. Các giá trị tài nguyên trong rule là thiết lập của HPC ban đầu và cần điều chỉnh theo quy định của hệ thống mới. `--jobs 2` giới hạn số job do Snakemake bên ngoài điều phối; Nextflow bên trong InterProScan có thể gửi thêm các job SLURM riêng.

Chỉ sau khi cấu hình và các thử nghiệm đại diện thành công, bỏ `-n -p` để thực thi mục tiêu đã chọn. Với quy trình dài, sử dụng phiên làm việc duy trì kết nối hoặc job điều phối theo quy định của HPC. Không chạy hai tiến trình điều phối trong cùng thư mục làm việc và không bỏ qua khóa Snakemake khi workflow khác đang hoạt động. Sau khi thay đổi mã, cấu hình hoặc dữ liệu, cần đọc lại kế hoạch vì Snakemake có thể lên lịch chạy lại các bước đã hoàn thành.

## Xuất sơ đồ DAG

Khi đã cài Graphviz:

```bash
snakemake -s workflow/Snakefile.full_repeat \
  --forceall --dag dot \
  -- results/full_repeat.complete > workflow.dot

dot -Tpdf workflow.dot -o workflow.pdf
```

Lệnh này chỉ xuất sơ đồ, không thực thi job. DAG phản ánh cấu hình hiện tại, bao gồm việc có chọn consensus repeat sẵn có hay không; nó không chứng minh các bước đã hoàn thành thành công.

## Các đầu ra chính

| Đầu ra | Nội dung |
| --- | --- |
| `results/hifiasm/primary.fa` | Assembly contig chính |
| `results/purge/purged.fa` | Assembly sau purge_dups |
| `results/quast_purge/report.txt` | Báo cáo QUAST |
| `results/repeatclassifier/consensi.fa.classified` | Thư viện repeat đã phân loại |
| `results/repeatmasker_classified/purged.fa.masked` | Assembly che mềm; file `.out` và `.tbl` nằm cùng thư mục |
| `results/full_repeat/galba/galba.gff3` | Kết quả dự đoán gene bằng GALBA |
| `results/full_repeat/proteins/longest.fa` | Bộ protein đại diện gốc |
| `results/full_repeat/proteins/longest.search.fa` | Bản dùng để tìm kiếm sau khi thay `.` bằng `X` |
| `results/full_repeat/proteins/normalization.tsv` | Danh sách protein được thay ký tự trong bản tìm kiếm |
| `results/full_repeat/eggnog/galba.emapper.annotations` | Chú giải eggNOG |
| `results/full_repeat/swissprot/swissprot_hits.tsv` | Kết quả căn chỉnh DIAMOND với Swiss-Prot |
| `results/full_repeat/interpro/results/galba_rm_interpro_multi.tsv` | Kết quả InterProScan |
| `results/full_repeat/final/` | GFF3 đại diện, CDS FASTA và kết quả kiểm tra CDS–protein |

Báo cáo BUSCO nằm trong `results/full_repeat/busco_genome/` và `results/full_repeat/busco_protein/`. Các file `.done` tương ứng được tạo sau khi tìm thấy báo cáo tóm tắt. Marker không tự xác nhận chất lượng sinh học; nếu xóa báo cáo mà không xử lý marker tương ứng, workflow có thể vẫn coi bước đó đã hoàn tất. Bước kiểm tra CDS–protein dùng file protein đại diện gốc; bản tìm kiếm giữ nguyên định danh protein và ghi nhận thay đổi trong bảng kiểm tra.

## Theo dõi và khôi phục

Log điều phối Snakemake nằm trong `.snakemake/log/`, còn log job SLURM nằm trong `.snakemake/slurm_logs/`. Dùng `squeue` để xem job đang chờ hoặc đang chạy, `sacct` để kiểm tra job đã kết thúc và xem log của rule tương ứng khi có lỗi. InterProScan cũng lưu thư mục làm việc và log Nextflow trong thư mục đầu ra của nó.

Cần giữ lại log và thư mục của job lỗi trước khi khôi phục. Một lần chạy BUSCO lỗi có thể để lại thư mục khiến lần chạy cùng tên tiếp theo không bắt đầu được; cần kiểm tra và lưu lại thư mục đó trước khi thử lại. GALBA trong bản dự thảo tạo thư mục riêng cho từng lần thử. Thư mục làm việc RepeatModeler có thể chứa consensus và căn chỉnh dùng để phục hồi thay vì tính lại từ đầu. `--rerun-incomplete` có thể lên lịch lại những đầu ra được đánh dấu chưa hoàn chỉnh, nhưng không tự giải quyết các thư mục dở dang của từng phần mềm hoặc bảo đảm kết quả trước đó không thay đổi.

## Khả năng triển khai và các giới hạn

- Workflow còn chứa đường dẫn tuyệt đối, tên account/partition, container bind và giả định về cơ sở dữ liệu của HPC ban đầu. Không thể kỳ vọng chạy nguyên trạng trên hệ thống khác.
- Nhánh RepeatModeler từ đầu và toàn bộ workflow đã điều chỉnh cần được kiểm thử end-to-end. Lần dry-run hiện có sử dụng file consensus sẵn có.
- Workflow chưa tự động hợp nhất bảng chú giải từ cả ba nguồn hoặc tạo toàn bộ hình khóa luận.
- Bước chuẩn hóa thay mọi dấu `.` trong dòng trình tự protein bằng `X`; cần xem `normalization.tsv` và tìm nguyên nhân nếu số lượng thay thế bất thường.
- Các file `.done` chỉ cho biết lệnh và bước kiểm tra đầu ra được khai báo đã hoàn tất; cần đánh giá riêng các báo cáo chất lượng và chú giải.
- Dự án hiện chưa công bố giấy phép, phiên bản phát hành hoặc thông tin trích dẫn. Cần bổ sung sau khi chủ dự án lựa chọn; không mặc định có quyền phân phối lại cơ sở dữ liệu hoặc container của bên thứ ba.
